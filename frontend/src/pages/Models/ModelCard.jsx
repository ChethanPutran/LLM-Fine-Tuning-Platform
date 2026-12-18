// Model card of a version (d21 "ModelCard"): editable narrative sections, training data, metrics by slice, key
// facts and a usage snippet; edit, export as PDF, share, and links to lineage and the evaluation report.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, Link, Paper, TextField, Typography } from '@mui/material';
import { Link as RouterLink, useParams } from 'react-router-dom';
import { PreviewBadge, StatusDot, ToolbarActions } from '../../components/ui';
import PageHeading from '../../components/ui/PageHeading';
import SliceTable from '../../components/ui/SliceTable';
import CodeBlock from '../../components/ui/CodeBlock';
import KeyValueList from '../../components/ui/KeyValueList';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { runAction, errorText, PLANNED_ACTION_TEXT } from '../../utils/plannedAction';
import { saveBlob } from '../../utils/download';
import { getModelCard, modelCardPdf, saveModelCard } from './api';

const shortDate = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' }) : '');

const Section = ({ title, children }) => (
  <Box>
    <Typography component="h3" sx={{ fontSize: 15, fontWeight: 700, mb: 0.75 }}>{title}</Typography>
    {children}
  </Box>
);

const Text = ({ children }) => (
  <Typography sx={{ fontSize: 13, lineHeight: 1.55, whiteSpace: 'pre-wrap' }}>{children}</Typography>
);

// The editable sections: (key, title, multiline list?) in the card's reading order.
const EDITABLE = [
  ['summary', 'Summary'],
  ['intended_use', 'Intended use'],
  ['out_of_scope', 'Out-of-scope uses (one per line)', true],
  ['limitations', 'Limitations and risks'],
  ['ethical_considerations', 'Ethical considerations'],
  ['licence', 'Licence'],
];

function Editor({ card, onCancel, onSaved }) {
  const [draft, setDraft] = useState(() => ({
    ...card.sections, out_of_scope: card.sections.out_of_scope.join('\n'), notes: card.training_data?.notes || '',
  }));
  const [error, setError] = useState(null);
  const save = async () => {
    const sections = { ...draft, out_of_scope: draft.out_of_scope.split('\n').map((l) => l.trim()).filter(Boolean) };
    delete sections.notes;
    const result = await runAction(
      () => saveModelCard(card.model_name, card.version, { sections, training_data_notes: draft.notes || null }), 'Model card saved.',
    );
    if (result.severity === 'error') setError(result.text);
    else onSaved(result);
  };
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.75 }}>
      {error && <Alert severity="error">{error}</Alert>}
      {EDITABLE.map(([key, label]) => (
        <TextField key={key} label={label} multiline minRows={key === 'summary' || key === 'licence' ? 1 : 3} size="small"
                   value={draft[key]} onChange={(e) => setDraft((d) => ({ ...d, [key]: e.target.value }))} />
      ))}
      {card.training_data && (
        <TextField label="Training data notes" multiline minRows={2} size="small" value={draft.notes}
                   onChange={(e) => setDraft((d) => ({ ...d, notes: e.target.value }))} />
      )}
      <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end' }}>
        <Button onClick={onCancel}>Cancel</Button>
        <Button variant="contained" onClick={save}>Save</Button>
      </Box>
    </Box>
  );
}

export default function ModelCard() {
  const { modelName, version } = useParams();
  const [editing, setEditing] = useState(false);
  const [notice, setNotice] = useState(null);
  const loader = useCallback(() => getModelCard(modelName, version), [modelName, version]);
  const { data: card, error, reload } = useApiData(loader);
  const preview = isPreview(card);

  const exportPdf = async () => {
    try {
      saveBlob(await modelCardPdf(modelName, version), `${modelName}-v${version}-card.pdf`);
    } catch (err) {
      setNotice(err?.httpStatus === 501 ? { severity: 'info', text: PLANNED_ACTION_TEXT } : { severity: 'error', text: errorText(err) });
    }
  };
  const share = () => {
    navigator.clipboard?.writeText(window.location.href);
    setNotice({ severity: 'success', text: 'Link to this model card copied.' });
  };

  const modelPath = `/models/${encodeURIComponent(modelName)}`;
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1200 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        {card?.stage && <StatusDot tone={stateTone(card.stage)} label={statusLabel(card.stage)} />}
        <Button size="small" variant="outlined" disabled={!card || editing} onClick={() => setEditing(true)}>Edit</Button>
        <Button size="small" variant="outlined" onClick={exportPdf}>Export PDF</Button>
        <Button size="small" variant="contained" onClick={share}>Share…</Button>
      </ToolbarActions>
      <PageHeading
        title={`Model card · ${modelName} v${version}`}
        subtitle={<><Link component={RouterLink} to="/models">Models</Link> › <Link component={RouterLink} to={modelPath}>{modelName}</Link> › v{version}</>}
      />
      {error && <Alert severity="error">{error}</Alert>}
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}
      {card && (
        <Box sx={{ display: 'flex', gap: 3, alignItems: 'flex-start', flexWrap: { xs: 'wrap', md: 'nowrap' } }}>
          <Paper variant="outlined" sx={{ flex: '1 1 0', minWidth: 0, p: 3, borderRadius: '10px', display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Box>
              <Typography sx={{ fontSize: 24, fontWeight: 700 }}>{card.model_name} v{card.version}</Typography>
              <Typography variant="caption">
                {card.sections.summary}
                {card.updated_at ? ` · updated ${shortDate(card.updated_at)}${card.updated_by ? ` by ${card.updated_by}` : ''}` : ''}
              </Typography>
            </Box>
            {editing ? (
              <Editor card={card} onCancel={() => setEditing(false)}
                      onSaved={(n) => { setNotice(n); setEditing(false); reload(); }} />
            ) : (
              <>
                <Section title="Intended use"><Text>{card.sections.intended_use}</Text></Section>
                <Section title="Out-of-scope uses">
                  <Box component="ul" sx={{ m: 0, pl: 2.25, fontSize: 13, lineHeight: 1.6 }}>
                    {card.sections.out_of_scope.map((line) => <li key={line}>{line}</li>)}
                  </Box>
                </Section>
                {card.training_data && (
                  <Section title="Training data">
                    <Text>
                      <Link component={RouterLink} to="/datasets">{card.training_data.dataset_name}</Link>
                      {`: ${card.training_data.samples.toLocaleString()} samples, split ${card.training_data.split}.`}
                      {card.training_data.notes ? ` ${card.training_data.notes}` : ''}
                    </Text>
                  </Section>
                )}
                <Section title="Metrics by slice"><SliceTable slices={card.slices} showDelta={false} /></Section>
                <Section title="Limitations and risks"><Text>{card.sections.limitations}</Text></Section>
                <Section title="Ethical considerations"><Text>{card.sections.ethical_considerations}</Text></Section>
                {Object.keys(card.usage || {}).length > 0 && (
                  <Section title="How to use"><CodeBlock title={Object.keys(card.usage)[0]} code={Object.values(card.usage)[0]} /></Section>
                )}
              </>
            )}
          </Paper>
          <Paper variant="outlined" sx={{ flex: '0 0 250px', p: 2, borderRadius: '10px', bgcolor: 'action.hover', display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            <Typography variant="caption" sx={{ fontWeight: 600, letterSpacing: 0.5 }}>KEY FACTS</Typography>
            <KeyValueList labelWidth={90} rows={[
              ['Licence', card.sections.licence],
              ...card.facts.filter((f) => f.key !== 'licence').map((f) => [f.label, f.value]),
            ]} />
            <Link component={RouterLink} to={`${modelPath}?version=${version}`} sx={{ fontSize: 12 }}>View lineage →</Link>
            {card.evaluation_report_id && (
              <Link component={RouterLink} to={`/evaluation/${encodeURIComponent(card.evaluation_report_id)}`} sx={{ fontSize: 12 }}>
                Full evaluation report →
              </Link>
            )}
          </Paper>
        </Box>
      )}
    </Box>
  );
}
