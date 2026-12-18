// Co-editing (d21 "CoEditing"): comment threads pinned to nodes and the revision history, in a side panel next to
// the canvas. Data: GET/POST/PATCH /model-graphs/{id}/comments (+ replies) and GET .../revisions. Live presence
// needs the planned /live WebSocket, which is not served yet, so it is not shown.
import { useState } from 'react';
import { Alert, Box, Button, Chip, Link, Tab, Tabs, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import ViewFrame from '../../../../components/ui/ViewFrame';
import CommentThread from '../../../../components/ui/CommentThread';
import { formatTime } from '../../../../utils/format';
import { isPreview } from '../../../../services/contractPreview';
import { PLANNED_NOTICE, errorText, useLoad } from './viewUtils.js';
import { addComment, getRevisions, listComments, replyComment, resolveComment } from '../../api.js';

const STATUSES = ['open', 'resolved', 'all'];

export default function CommentsPanel({ onClose, graphId, definition, catalog, selection, onSelect }) {
  const [tab, setTab] = useState('comments');
  const [status, setStatus] = useState('open');
  const [openId, setOpenId] = useState(null);
  const [draft, setDraft] = useState('');
  const [notice, setNotice] = useState(null);
  const comments = useLoad(() => listComments(graphId, status), `${graphId}|${status}`);
  const revisions = useLoad(() => getRevisions(graphId), tab === 'history' ? graphId : null);

  const list = Array.isArray(comments.data) ? comments.data : [];
  const current = list.find((c) => c.id === openId) || list[0];
  const others = list.filter((c) => c !== current);
  const node = definition?.nodes?.find((n) => n.id === selection);
  const nodeLabel = node ? catalog?.byId?.[node.op]?.label || node.id : null;
  const showNode = (uid) => {
    const n = definition?.nodes?.find((x) => x.uid === uid || x.id === uid);
    if (n) onSelect(n.id);
  };

  /** Run a write; a planned endpoint shows the notice instead of pretending it worked. Resolves to true on success. */
  const write = (call, apply) =>
    call()
      .then((r) => {
        if (isPreview(r)) {
          setNotice({ severity: 'warning', text: PLANNED_NOTICE });
          return false;
        }
        setNotice(null);
        apply(r);
        return true;
      })
      .catch((err) => {
        setNotice({ severity: 'error', text: errorText(err) });
        return false;
      });

  const replace = (c) => comments.setData(list.map((x) => (x.id === c.id ? c : x)));

  return (
    <ViewFrame
      panel
      width={400}
      onClose={onClose}
      title="Comments"
      subtitle="Threads pinned to nodes; they follow the node when it moves"
      preview={comments.preview}
    >
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ minHeight: 36, px: 1, borderBottom: 1, borderColor: 'divider' }}>
        <Tab value="comments" label={`Comments ${list.length}`} sx={{ minHeight: 36, py: 0 }} />
        <Tab value="history" label="History" sx={{ minHeight: 36, py: 0 }} />
      </Tabs>
      {tab === 'comments' && (
        <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
          <ToggleButtonGroup size="small" exclusive value={status} onChange={(_, v) => v && setStatus(v)} sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12, textTransform: 'capitalize' } }}>
            {STATUSES.map((s) => <ToggleButton key={s} value={s}>{s}</ToggleButton>)}
          </ToggleButtonGroup>
          {notice && <Alert severity={notice.severity}>{notice.text}</Alert>}
          {comments.error && <Alert severity="error">{comments.error}</Alert>}

          {current && (
            <Box sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25, bgcolor: 'background.paper' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Typography sx={{ fontSize: 13, fontWeight: 600, flex: 1 }}>On “{current.node_label}”</Typography>
                {current.resolved && <Chip size="small" label="Resolved" />}
                <Button size="small" variant="outlined" onClick={() => write(() => resolveComment(graphId, current.id, !current.resolved), replace)}>
                  {current.resolved ? 'Reopen' : '✓ Resolve'}
                </Button>
              </Box>
              <CommentThread
                messages={[current, ...(current.replies || [])]}
                replyPlaceholder="Reply, @ to mention…"
                onReply={(text) => write(() => replyComment(graphId, current.id, text), (r) => replace({ ...current, replies: [...(current.replies || []), r] }))}
                footer={<Link component="button" variant="caption" onClick={() => showNode(current.node_uid)}>Show node · {current.node_uid}</Link>}
              />
            </Box>
          )}
          {!comments.loading && !list.length && <Typography variant="body2" color="text.secondary">No {status === 'all' ? '' : `${status} `}threads.</Typography>}

          {others.length > 0 && (
            <>
              <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', textTransform: 'uppercase', letterSpacing: 0.4 }}>Other threads</Typography>
              {others.map((c) => (
                <Box key={c.id} onClick={() => setOpenId(c.id)} sx={{ cursor: 'pointer', border: 1, borderColor: 'divider', borderRadius: '8px', p: 1, '&:hover': { bgcolor: 'action.hover' } }}>
                  <Typography sx={{ fontSize: 12 }}><b>{c.node_label}</b> · {c.author?.name}</Typography>
                  <Typography noWrap sx={{ fontSize: 12 }}>{c.text}</Typography>
                  <Typography variant="caption" color="text.secondary">{(c.replies || []).length} replies · {c.resolved ? 'resolved' : 'open'}</Typography>
                </Box>
              ))}
            </>
          )}

          <Box sx={{ borderTop: 1, borderColor: 'divider', pt: 1.5, display: 'flex', flexDirection: 'column', gap: 0.75 }}>
            <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{node ? `New thread on “${nodeLabel}”` : 'Select a node on the canvas to start a thread'}</Typography>
            <TextField size="small" multiline maxRows={4} placeholder="Comment, @ to mention…" value={draft} disabled={!node} onChange={(e) => setDraft(e.target.value)} />
            <Box>
              <Button
                size="small"
                variant="contained"
                disabled={!node || !draft.trim()}
                onClick={() => write(() => addComment(graphId, { node_uid: node.uid || node.id, text: draft.trim() }), (c) => { comments.setData([c, ...list]); setOpenId(c.id); setDraft(''); })}
              >
                Comment
              </Button>
            </Box>
          </Box>
        </Box>
      )}
      {tab === 'history' && (
        <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 0.75 }}>
          {revisions.error && <Alert severity="error">{revisions.error}</Alert>}
          {(Array.isArray(revisions.data) ? revisions.data : []).map((r, i, all) => (
            <Box key={r.hash} sx={{ borderBottom: 1, borderColor: 'divider', pb: 0.75 }}>
              <Typography sx={{ fontSize: 12, fontWeight: 600 }}>rev {r.number ?? all.length - i}{r.author?.name ? ` · ${r.author.name}` : ''}</Typography>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>{formatTime(r.created_at)}</Typography>
              <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>{String(r.hash).slice(0, 19)}…</Typography>
            </Box>
          ))}
        </Box>
      )}
    </ViewFrame>
  );
}
