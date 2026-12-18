// Automations (redesign screen "Automations"): rules that run pipelines on a trigger. A source list of the project's
// automations, and the selected one as WHEN → IF → THEN cards with its run history. Types and their fields come from
// GET /automations/catalog.
import { useCallback, useEffect, useState } from 'react';
import { Alert, Box, Button, LinearProgress, TextField, Typography } from '@mui/material';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import { isPreview } from '../../services/contractPreview.js';
import { errorText, runAction } from '../../utils/plannedAction';
import * as api from './api';
import AutomationList from './AutomationList.jsx';
import StepCards from './StepCards.jsx';
import RunHistory from './RunHistory.jsx';

const newDraft = (catalog) => ({
  id: null,
  name: 'New automation',
  enabled: true,
  revision: null,
  trigger: { type: catalog.triggers.find((t) => !t.disabled)?.id || catalog.triggers[0]?.id || '', config: {} },
  conditions: [],
  actions: [],
});

export default function Automations() {
  const [catalog, setCatalog] = useState(null);
  const [list, setList] = useState({ items: [], loaded: false });
  const [selectedId, setSelectedId] = useState(null);
  const [draft, setDraft] = useState(null);
  const [runs, setRuns] = useState({ items: [], error: null });
  const [pickers, setPickers] = useState({ datasets: [], pipelines: [] });
  const [preview, setPreview] = useState({});
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [version, setVersion] = useState(0);

  const markPreview = useCallback((key, data) => setPreview((p) => ({ ...p, [key]: isPreview(data) })), []);
  const fail = (err) => setNotice({ severity: 'error', text: errorText(err) });

  useEffect(() => {
    let cancelled = false;
    api.getCatalog().then((c) => { if (!cancelled) { setCatalog(c); markPreview('catalog', c); } }).catch((e) => !cancelled && fail(e));
    Promise.allSettled([api.listDatasets(), api.listPipelines()]).then(([ds, pl]) => {
      if (cancelled) return;
      setPickers({
        datasets: ds.status === 'fulfilled' && Array.isArray(ds.value) ? ds.value.map((d) => ({ value: d.id, label: d.name })) : [],
        pipelines: pl.status === 'fulfilled' && Array.isArray(pl.value) ? pl.value.map((p) => ({ value: p.id, label: p.name })) : [],
      });
    });
    return () => { cancelled = true; };
  }, [markPreview]);

  useEffect(() => {
    let cancelled = false;
    api.listAutomations()
      .then((items) => {
        if (cancelled) return;
        setList({ items: Array.isArray(items) ? items : [], loaded: true });
        markPreview('list', items);
        setSelectedId((id) => id ?? items?.[0]?.id ?? null);
      })
      .catch((e) => { if (!cancelled) { setList({ items: [], loaded: true }); fail(e); } });
    return () => { cancelled = true; };
  }, [version, markPreview]);

  useEffect(() => {
    if (!selectedId) return undefined;
    let cancelled = false;
    api.getAutomation(selectedId)
      .then((a) => { if (!cancelled) { setDraft(a); markPreview('detail', a); } })
      .catch((e) => !cancelled && fail(e));
    api.listRuns(selectedId)
      .then((page) => { if (!cancelled) setRuns({ items: page?.items || [], error: null }); })
      .catch((e) => { if (!cancelled) setRuns({ items: [], error: errorText(e) }); });
    return () => { cancelled = true; };
  }, [selectedId, markPreview]);

  const select = (id) => { setNotice(null); setSelectedId(id); };

  const act = async (call, onData, doneText) => {
    setBusy(true);
    const outcome = await runAction(call, doneText);
    setBusy(false);
    if (outcome.data) { onData?.(outcome.data); setVersion((v) => v + 1); }
    setNotice(outcome.text ? outcome : null);
  };

  const save = () => act(
    () => (draft.id ? api.saveAutomation(draft.id, api.toWrite(draft, draft.revision)) : api.createAutomation(api.toWrite(draft))),
    (saved) => { setDraft(saved); setSelectedId(saved.id); },
    'Saved.',
  );
  const duplicate = () => act(() => api.createAutomation(api.toWrite({ ...draft, name: `${draft.name} (copy)` })), (saved) => setSelectedId(saved.id));
  const toggle = (a, enabled) => act(() => api.toggleAutomation(a.id, enabled));
  const runNow = () => act(() => api.runNow(draft.id), null, 'Run started.');
  const createNew = () => { setNotice(null); setSelectedId(null); setRuns({ items: [], error: null }); setDraft(newDraft(catalog)); };

  const optionsFor = (field) => {
    if (field.options) return null;
    if (field.key === 'dataset_id') return pickers.datasets;
    if (field.key === 'pipeline_id') return pickers.pipelines;
    return null;
  };

  const actionNotes = draft && catalog
    ? draft.actions.map((a) => catalog.actions.find((s) => s.id === a.type)?.description).filter(Boolean)
    : [];
  const showPreview = Object.values(preview).some(Boolean);

  return (
    <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '290px minmax(0, 1fr)' }, maxWidth: 1500 }}>
      <ToolbarActions>
        <PreviewBadge show={showPreview} />
        <Button variant="outlined" onClick={runNow} disabled={busy || !draft?.id}>Run Now</Button>
        <Button variant="outlined" onClick={duplicate} disabled={busy || !draft}>Duplicate</Button>
        <Button variant="contained" onClick={save} disabled={busy || !draft || !draft.name?.trim()}>Save</Button>
      </ToolbarActions>

      <AutomationList automations={list.items} selectedId={selectedId} onSelect={select} onToggle={toggle} onNew={createNew} />

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, minWidth: 0 }}>
        {(!catalog || !list.loaded) && <LinearProgress />}
        {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}
        {draft && catalog && (
          <>
            <Box>
              <TextField
                variant="standard"
                fullWidth
                value={draft.name}
                onChange={(e) => setDraft({ ...draft, name: e.target.value })}
                slotProps={{ input: { disableUnderline: true, sx: { fontSize: 15, fontWeight: 700 } }, htmlInput: { 'aria-label': 'Automation name' } }}
              />
              {(draft.created_by || draft.run_as) && (
                <Typography variant="caption">
                  {[draft.created_by && `Created by ${draft.created_by.name}`, draft.run_as && `runs as the ${draft.run_as}`].filter(Boolean).join(' · ')}
                </Typography>
              )}
            </Box>
            <StepCards automation={draft} catalog={catalog} optionsFor={optionsFor} onChange={setDraft} />
            {actionNotes.map((text) => <Alert key={text} severity="info" icon={false}>{text}</Alert>)}
            {draft.id && <RunHistory runs={runs.items} error={runs.error} />}
          </>
        )}
        {!draft && list.loaded && list.items.length === 0 && (
          <Typography variant="body2" color="text.secondary">Create an automation to run a pipeline on a schedule or when data changes.</Typography>
        )}
      </Box>
    </Box>
  );
}
