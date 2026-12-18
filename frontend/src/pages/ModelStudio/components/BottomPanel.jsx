// Problems, generated code and dry-run (d09 §11.3, d12, d09 §13).
import { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  IconButton,
  MenuItem,
  TextField,
  Tab,
  Tabs,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  ContentCopy,
  Download,
  ErrorOutline,
  InfoOutlined,
  PlayArrow,
  WarningAmber,
} from '@mui/icons-material';
import { formatBytes } from '../../../utils/format';

const icons = {
  error: <ErrorOutline fontSize="small" color="error" />,
  warning: <WarningAmber fontSize="small" color="warning" />,
  info: <InfoOutlined fontSize="small" color="info" />,
};

const TARGET_FIELDS = ['backend', 'device', 'precision'];

// Run target for passes P4/P5: one select per GraphTarget field, options and defaults from its JSON Schema.
const TargetBar = ({ schema, target, onTarget, info }) => {
  const props = schema?.properties || {};
  return (
    <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap', px: 1.5, py: 1, borderBottom: 1, borderColor: 'divider' }}>
      <Typography variant="caption" color="text.secondary">Run target</Typography>
      {TARGET_FIELDS.filter((f) => props[f]?.enum).map((f) => (
        <Tooltip key={f} title={props[f].description || ''} placement="top">
          <TextField
            select
            size="small"
            label={props[f].title || f}
            value={target[f] ?? props[f].default}
            onChange={(e) => onTarget({ ...target, [f]: e.target.value })}
            sx={{ minWidth: 120 }}
          >
            {props[f].enum.map((v) => (
              <MenuItem key={v} value={v}>{v}</MenuItem>
            ))}
          </TextField>
        </Tooltip>
      ))}
      {info && (
        <Typography variant="caption" color="text.secondary">
          {info.resolved_device.toUpperCase()}, {formatBytes(info.device_memory_bytes)}
          {info.training_bytes_estimate != null ? `; training needs about ${formatBytes(info.training_bytes_estimate)}` : ''}
        </Typography>
      )}
    </Box>
  );
};

const Problems = ({ report, validating, onSelect, onFix }) => {
  if (!report) {
    return (
      <Box sx={{ p: 2, display: 'flex', gap: 1, alignItems: 'center' }}>
        <CircularProgress size={16} /> <Typography variant="body2">Validating…</Typography>
      </Box>
    );
  }
  const items = report.diagnostics || [];
  if (items.length === 0) {
    return (
      <Alert severity="success" sx={{ m: 1 }}>
        No problems. Every edge has a checked shape{validating ? ' (re-checking…)' : ''}.
      </Alert>
    );
  }
  return (
    <Box>
      {items.map((d, i) => (
        <Box
          key={`${d.code}-${i}`}
          onClick={() => d.node && onSelect(d.node)}
          sx={{
            display: 'flex',
            gap: 1,
            alignItems: 'flex-start',
            px: 1.5,
            py: 0.75,
            borderBottom: 1,
            borderColor: 'divider',
            cursor: d.node ? 'pointer' : 'default',
            '&:hover': { bgcolor: 'action.hover' },
          }}
        >
          <Box sx={{ mt: 0.25 }}>{icons[d.severity] || icons.info}</Box>
          <Box sx={{ flex: 1 }}>
            <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              <Chip size="small" label={d.code} sx={{ height: 18, fontSize: 10, fontFamily: 'monospace' }} />
              {d.node && (
                <Typography variant="caption" sx={{ fontFamily: 'monospace', color: 'text.secondary' }}>
                  {d.node}
                  {d.param ? `.${d.param}` : ''}
                </Typography>
              )}
            </Box>
            <Typography variant="body2">{d.message}</Typography>
            {d.fixes?.length > 0 && (
              <Box sx={{ display: 'flex', gap: 1, mt: 0.5, flexWrap: 'wrap' }}>
                {d.fixes.map((fix, j) => (
                  <Button
                    key={j}
                    size="small"
                    variant={j === 0 ? 'contained' : 'outlined'}
                    onClick={(e) => {
                      e.stopPropagation();
                      onFix(fix.op);
                    }}
                    sx={{ textTransform: 'none', py: 0 }}
                  >
                    {fix.label}
                  </Button>
                ))}
              </Box>
            )}
          </Box>
        </Box>
      ))}
    </Box>
  );
};

const Code = ({ code, error, loading }) => {
  const [copied, setCopied] = useState(false);
  if (loading) {
    return (
      <Box sx={{ p: 2 }}>
        <CircularProgress size={16} />
      </Box>
    );
  }
  if (error) return <Alert severity="info" sx={{ m: 1 }}>{error}</Alert>;
  if (!code) return null;
  const source = code.files['model.py'];
  const download = () => {
    const url = URL.createObjectURL(new Blob([source], { type: 'text/x-python' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'model.py';
    a.click();
    URL.revokeObjectURL(url);
  };
  return (
    <Box sx={{ position: 'relative' }}>
      <Box sx={{ position: 'absolute', right: 8, top: 4, display: 'flex', gap: 0.5 }}>
        <Tooltip title={copied ? 'Copied' : 'Copy'}>
          <IconButton
            size="small"
            onClick={() => {
              navigator.clipboard?.writeText(source);
              setCopied(true);
            }}
          >
            <ContentCopy fontSize="small" />
          </IconButton>
        </Tooltip>
        <Tooltip title="Download model.py">
          <IconButton size="small" onClick={download}>
            <Download fontSize="small" />
          </IconButton>
        </Tooltip>
      </Box>
      <Box
        component="pre"
        data-testid="generated-code"
        sx={{ m: 0, p: 1.5, fontSize: 12, fontFamily: 'monospace', whiteSpace: 'pre', overflow: 'auto' }}
      >
        {source}
      </Box>
    </Box>
  );
};

const DryRun = ({ result, running, disabled, onRun }) => (
  <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1 }}>
    <Typography variant="body2" sx={{ color: 'text.secondary' }}>
      Builds the generated module and runs one forward pass on the meta device (no memory, no compute) with the example
      sizes, then compares the output shapes with the static ones.
    </Typography>
    <Box>
      <Button
        size="small"
        variant="contained"
        startIcon={running ? <CircularProgress size={14} color="inherit" /> : <PlayArrow />}
        disabled={disabled || running}
        onClick={onRun}
      >
        Run dry-run
      </Button>
    </Box>
    {result && (
      <Alert severity={result.ok ? 'success' : 'error'}>
        {result.ok
          ? `Forward pass on ${result.device} in ${result.seconds}s: ${Object.entries(result.outputs || {})
              .map(([k, v]) => `${k} [${v.join(', ')}]`)
              .join(', ')}. Static shapes confirmed.`
          : result.error || `Shapes differ: ${JSON.stringify(result.mismatches)}`}
      </Alert>
    )}
  </Box>
);

const BottomPanel = ({
  tab,
  onTab,
  report,
  validating,
  targetSchema,
  target,
  onTarget,
  code,
  codeError,
  codeLoading,
  dryRun,
  onSelect,
  onFix,
}) => {
  const errors = report?.counts?.errors || 0;
  const warnings = report?.counts?.warnings || 0;
  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
      <Tabs value={tab} onChange={(_, v) => onTab(v)} sx={{ minHeight: 36, borderBottom: 1, borderColor: 'divider' }}>
        <Tab
          value="problems"
          sx={{ minHeight: 36, py: 0 }}
          label={`Problems${errors || warnings ? ` (${errors} errors, ${warnings} warnings)` : ''}`}
        />
        <Tab value="code" sx={{ minHeight: 36, py: 0 }} label="PyTorch code" />
        <Tab value="dryrun" sx={{ minHeight: 36, py: 0 }} label="Dry-run" />
      </Tabs>
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        {tab === 'problems' && targetSchema && (
          <TargetBar schema={targetSchema} target={target} onTarget={onTarget} info={report?.target} />
        )}
        {tab === 'problems' && <Problems report={report} validating={validating} onSelect={onSelect} onFix={onFix} />}
        {tab === 'code' && <Code code={code} error={codeError} loading={codeLoading} />}
        {tab === 'dryrun' && (
          <DryRun result={dryRun.result} running={dryRun.running} disabled={!report?.valid} onRun={dryRun.run} />
        )}
      </Box>
    </Box>
  );
};

export default BottomPanel;
