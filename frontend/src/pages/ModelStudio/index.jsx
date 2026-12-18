// Model Studio (docs/design/d10-visual-editor.md): draw a model graph, see every edge's shape checked by the backend,
// fix problems in one click, read the generated PyTorch and confirm it with a dry-run.
// The MGIR document is the source of truth; React Flow is a controlled view of it.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  IconButton,
  MenuItem,
  Paper,
  Snackbar,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  AccountTree,
  Download,
  FolderOpen,
  Input as ImportIcon,
  NoteAdd,
  PlayArrow,
  Redo,
  Save,
  Undo,
  CenterFocusStrong,
  GroupWork,
  CompareArrows,
  Flag,
} from '@mui/icons-material';

import { apiService } from '../../services/api.jsx';
import { STORAGE_PREFIX, usePersistentState } from '../../hooks/usePersistentState.js';
import { setBuilderPrefill } from '../../utils/builderPrefill.js';
import Palette from './components/Palette.jsx';
import Inspector from './components/Inspector.jsx';
import BottomPanel from './components/BottomPanel.jsx';
import GraphDialog from './components/GraphDialog.jsx';
import StudioViews from './components/StudioViews.jsx';
import { ComponentNode, GraphInputNode, GraphOutputNode, SubgraphFrameNode } from './components/StudioNodes.jsx';
import { DRAG_TYPE, VALIDATE_DEBOUNCE_MS } from './constants.js';
import {
  GRAPH_IN,
  GRAPH_OUT,
  addGraphPort,
  addNode,
  addDiscriminator,
  addObjective,
  applyFix,
  applyPositions,
  connect,
  definitionRole,
  edgeId,
  editingDefinition,
  editingName,
  expandInstance,
  groupIntoSubgraph,
  instancePreview,
  mainDefinitionName,
  moveNode,
  parseEndpoint,
  removeElements,
  renameNode,
  renamePort,
  sanitizeName,
  setInputType,
  setDefinitionParams,
  setParam,
  setSymbolExample,
  setEditing,
  tidyLayout,
  withDefinitions,
} from './mgirOps.js';
import { elkLayout } from './layout.js';
import { createStudioStore } from './store.js';
import { projectStorageKey } from '../../services/project.js';
import { ToolbarActions } from '../../components/ui';

// The unsaved draft belongs to the current project (switching projects reloads the app).
const DOC_KEY = STORAGE_PREFIX + projectStorageKey('modelStudio.doc');
// Readable zoom: tall graphs are scrolled rather than shrunk to illegible size.
const COLLAPSED_HEIGHT = 80; // approximate height of a closed instance node
const FIT_VIEW = { padding: 0.15, minZoom: 0.5, maxZoom: 1 };
const nodeTypes = {
  component: ComponentNode,
  graphInput: GraphInputNode,
  graphOutput: GraphOutputNode,
  subgraphFrame: SubgraphFrameNode,
};

const readStoredDoc = () => {
  try {
    const doc = JSON.parse(window.localStorage.getItem(DOC_KEY) || 'null');
    return doc?.pkg?.definitions ? doc : null;
  } catch {
    return null;
  }
};

// Module-level store: the document and its history survive leaving the page and coming back.
const useStudioStore = createStudioStore(readStoredDoc());

const semanticKey = (pkg) => {
  if (!pkg) return '';
  const { layout: _layout, ...rest } = pkg;
  return JSON.stringify(rest);
};

const errorText = (err) => err?.detail || err?.message || String(err);

const endpointKey = (ep) => {
  const e = parseEndpoint(ep);
  if (!e) return null;
  return e.node === GRAPH_IN || e.node === GRAPH_OUT ? { node: `${e.node}:${e.port}`, handle: e.port } : { node: e.node, handle: e.port };
};

function Studio() {
  const navigate = useNavigate();
  const { graphId: routeGraphId } = useParams();
  const flow = useReactFlow();
  const canvasRef = useRef(null);

  const [catalog, setCatalog] = useState(null);
  // Run target for validation passes P4/P5; the choices come from the backend (GraphTarget schema).
  const [target, setTarget] = usePersistentState('studio.target', {}, (v) => v !== null && typeof v === 'object');
  const targetKey = JSON.stringify(target);
  const [templates, setTemplates] = useState([]);
  const [loadError, setLoadError] = useState(null);
  const [reloadTick, setReloadTick] = useState(0);

  // The document {graphId, pkg, dirty} and its patch history (store.js); only the document is persisted.
  const doc = useStudioStore((s) => s.doc);
  const canUndo = useStudioStore((s) => s.past.length > 0);
  const canRedo = useStudioStore((s) => s.future.length > 0);
  const { load, commit, replace, beginGesture, endGesture, view, setMeta, undo, redo } = useStudioStore.getState();
  const pkg = doc?.pkg;
  const definition = useMemo(() => (pkg ? editingDefinition(pkg) : null), [pkg]);
  const defName = pkg ? editingName(pkg) : null;
  const isMain = pkg ? defName === mainDefinitionName(pkg) : true;

  // Selected canvas keys; the inspector shows the selection when exactly one is selected.
  const [selected, setSelected] = useState([]);
  const selection = selected.length === 1 ? selected[0] : null;
  const setSelection = useCallback((id) => setSelected(id ? [id] : []), []);
  const [measured, setMeasured] = useState({});
  const [reportState, setReportState] = useState({ key: null, report: null });
  const [codeState, setCodeState] = useState({ key: null, code: null, error: null });
  const [dryRunState, setDryRunState] = useState({ key: null, result: null, running: false });
  const [tab, setTab] = useState('problems');
  const [dialog, setDialog] = useState(null);
  const [saved, setSaved] = useState({ items: [], loading: false, error: null });
  const [toast, setToast] = useState(null);
  const [saving, setSaving] = useState(false);

  // The edited definition is part of the key: switching definitions re-validates.
  const key = useMemo(() => `${semanticKey(pkg)}|${pkg ? editingName(pkg) : ''}`, [pkg]);
  const studioCatalog = useMemo(() => withDefinitions(catalog, pkg), [catalog, pkg]);
  const report = reportState.report;
  const validating = reportState.key !== key;

  // ---- loading ---------------------------------------------------------------------------------------------------
  useEffect(() => {
    let alive = true;
    Promise.all([apiService.getModelComponents(), apiService.getModelTemplates()])
      .then(([components, tmpl]) => {
        if (!alive) return;
        const byId = Object.fromEntries(components.components.map((c) => [c.id, c]));
        setCatalog({ ...components, byId });
        setTemplates(tmpl);
        setLoadError(null);
        if (!useStudioStore.getState().doc) {
          load({ graphId: null, pkg: structuredClone(tmpl[1]?.package || tmpl[0].package), dirty: true });
        }
      })
      .catch((err) => alive && setLoadError(errorText(err)));
    return () => {
      alive = false;
    };
  }, [reloadTick]);

  // Open the graph named in the URL (/studio/models/:graphId).
  useEffect(() => {
    if (!routeGraphId || routeGraphId === useStudioStore.getState().doc?.graphId) return undefined;
    let alive = true;
    apiService
      .getModelGraph(routeGraphId)
      .then((g) => {
        if (alive) load({ graphId: g.id, pkg: g.package, dirty: false });
      })
      .catch((err) => alive && setToast({ severity: 'error', text: `Could not open ${routeGraphId}: ${errorText(err)}` }));
    return () => {
      alive = false;
    };
    // Only react to the URL; the current graph id is read at that moment.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routeGraphId]);

  useEffect(() => {
    try {
      if (doc) window.localStorage.setItem(DOC_KEY, JSON.stringify(doc));
    } catch {
      // storage full or disabled: keep working in memory
    }
  }, [doc]);

  // ---- validation (debounced; layout changes do not trigger it) ------------------------------------------------------
  useEffect(() => {
    if (!pkg) return undefined;
    let alive = true;
    const timer = setTimeout(() => {
      apiService
        .validateModelGraph(pkg, { definition: isMain ? null : defName, target: isMain ? target : null })
        .then((r) => alive && setReportState({ key, report: r }))
        .catch((err) =>
          alive &&
          setReportState({
            key,
            report: {
              valid: false,
              diagnostics: [{ code: 'E-SCHEMA', severity: 'error', message: formatSchemaError(err) }],
              counts: { errors: 1, warnings: 0 },
            },
          }),
        );
    }, VALIDATE_DEBOUNCE_MS);
    return () => {
      alive = false;
      clearTimeout(timer);
    };
    // `key` captures every semantic change of `pkg`; `targetKey` every change of the run target.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, targetKey]);

  // ---- code (generated when the Code tab is open and the graph is valid) --------------------------------------------
  const wantCode = tab === 'code' && reportState.key === key && report?.valid;
  useEffect(() => {
    if (!wantCode || codeState.key === key) return undefined;
    let alive = true;
    apiService
      .generateModelCode(pkg)
      .then((code) => alive && setCodeState({ key, code, error: null }))
      .catch((err) => alive && setCodeState({ key, code: null, error: errorText(err) }));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wantCode, key]);

  const codeError =
    tab === 'code' && reportState.key === key && report && !report.valid
      ? `Fix the ${report.counts?.errors} error(s) in Problems to generate code.`
      : codeState.key === key
        ? codeState.error
        : null;
  const codeLoading = tab === 'code' && !codeError && codeState.key !== key;

  // ---- history (store.js: Immer patches; a node drag is one gesture, one entry) ----------------------------------
  useEffect(() => {
    const onKey = (e) => {
      if (!(e.ctrlKey || e.metaKey) || e.target?.tagName === 'INPUT' || e.target?.tagName === 'TEXTAREA') return;
      if (e.key.toLowerCase() === 'z') {
        e.preventDefault();
        if (e.shiftKey) redo();
        else undo();
      } else if (e.key.toLowerCase() === 'y') {
        e.preventDefault();
        redo();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [undo, redo]);

  // Switching the edited definition is a view change: no undo step, no unsaved-changes flag.
  const showDefinition = useCallback(
    (name) => {
      view((p) => setEditing(p, name));
      setSelected([]);
      setTimeout(() => flow.fitView(FIT_VIEW), 50);
    },
    [flow],
  );

  // Subgraph instances opened in place on the parent canvas (a view state per edited definition, d10 §7).
  const [peeked, setPeeked] = useState({});
  const openInstances = useMemo(() => new Set(peeked[defName] || []), [peeked, defName]);
  const togglePeek = useCallback(
    (nodeId) =>
      setPeeked((all) => {
        const ids = all[defName] || [];
        return { ...all, [defName]: ids.includes(nodeId) ? ids.filter((x) => x !== nodeId) : [...ids, nodeId] };
      }),
    [defName],
  );

  // ---- derived canvas ----------------------------------------------------------------------------------------------
  const severities = useMemo(() => {
    const out = {};
    (report?.diagnostics || []).forEach((d) => {
      const target = d.node || (d.port ? `${GRAPH_IN}:${d.port}` : null);
      if (!target || (d.severity !== 'error' && d.severity !== 'warning')) return;
      if (out[target] !== 'error') out[target] = d.severity;
    });
    return out;
  }, [report]);

  // Open instances push the nodes below them down by the extra height of their frame (display only; drags are
  // mapped back in onNodesChange), so the parent graph stays readable around them.
  const shifts = useMemo(() => {
    const out = {};
    if (!definition || !openInstances.size) return out;
    const layout = pkg.layout?.[defName] || {};
    const keys = [
      ...definition.inputs.map((p) => `${GRAPH_IN}:${p.name}`),
      ...definition.nodes.map((n) => n.id),
      ...definition.outputs.map((p) => `${GRAPH_OUT}:${p.name}`),
    ];
    definition.nodes.forEach((n) => {
      const at = layout[n.id];
      const preview = at && openInstances.has(n.id) ? instancePreview(pkg, n, measured) : null;
      if (!preview) return;
      const extra = preview.height - COLLAPSED_HEIGHT;
      keys.forEach((k) => {
        if (k !== n.id && layout[k] && layout[k][1] > at[1]) out[k] = (out[k] || 0) + extra;
      });
    });
    return out;
  }, [definition, openInstances, pkg, defName, measured]);

  const nodes = useMemo(() => {
    if (!definition || !studioCatalog) return [];
    const layout = pkg.layout?.[defName] || {};
    const position = (k, i) => {
      const p = layout[k];
      return p ? { x: p[0], y: p[1] + (shifts[k] || 0) } : { x: 0, y: i * 110 };
    };
    const base = (id, type, i, data) => ({
      id,
      type,
      position: position(id, i),
      data,
      selected: selected.includes(id),
      measured: measured[id],
    });
    return [
      ...definition.inputs.map((p, i) =>
        base(`${GRAPH_IN}:${p.name}`, 'graphInput', i, {
          port: p,
          described: report?.inputs?.[p.name],
          severity: severities[`${GRAPH_IN}:${p.name}`],
        }),
      ),
      ...definition.nodes.map((n, i) => {
        const preview = openInstances.has(n.id) ? instancePreview(pkg, n, measured) : null;
        const data = { node: n, manifest: studioCatalog.byId[n.op], info: report?.nodes?.[n.id], severity: severities[n.id] };
        if (!preview) return base(n.id, 'component', i + 1, data);
        return {
          ...base(n.id, 'subgraphFrame', i + 1, {
            ...data,
            onCollapse: () => togglePeek(n.id),
            onOpen: () => showDefinition(n.op),
          }),
          width: preview.width,
          height: preview.height,
          measured: undefined,
        };
      }),
      ...definition.outputs.map((p, i) =>
        base(`${GRAPH_OUT}:${p.name}`, 'graphOutput', definition.nodes.length + i + 1, {
          port: p,
          described: report?.outputs?.[p.name],
        }),
      ),
      // Children after their frames (React Flow needs parents first); read-only.
      ...definition.nodes.flatMap((n) => {
        const preview = openInstances.has(n.id) ? instancePreview(pkg, n, measured) : null;
        return (preview?.children || []).map((c) => ({
          id: c.id,
          type: c.kind,
          parentId: n.id,
          extent: 'parent',
          position: c.position,
          draggable: false,
          selectable: false,
          connectable: false,
          deletable: false,
          measured: measured[c.id],
          data: c.node ? { node: c.node, manifest: studioCatalog.byId[c.node.op] } : { port: c.port },
        }));
      }),
    ];
  }, [definition, studioCatalog, pkg, defName, selected, measured, report, severities, openInstances, togglePeek, showDefinition, shifts]);

  const edges = useMemo(() => {
    if (!definition) return [];
    const types = Object.fromEntries((report?.edges || []).map((e) => [`${e.src}->${e.dst}`, e.type]));
    return definition.edges
      .map((e) => {
        const s = endpointKey(e.src);
        const t = endpointKey(e.dst);
        if (!s || !t) return null;
        const type = types[edgeId(e)];
        return {
          id: edgeId(e),
          source: s.node,
          sourceHandle: s.handle,
          target: t.node,
          targetHandle: t.handle,
          label: type ? type.label : undefined,
          labelStyle: { fontFamily: 'monospace', fontSize: 10 },
          labelBgPadding: [4, 2],
          labelBgBorderRadius: 4,
          markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16 },
          style: { strokeWidth: 1.5 },
        };
      })
      .filter(Boolean)
      .concat(
        definition.nodes.flatMap((n) => {
          const preview = openInstances.has(n.id) ? instancePreview(pkg, n) : null;
          return (preview?.edges || []).map((e) => ({
            id: e.id,
            source: e.source.node,
            sourceHandle: e.source.handle,
            target: e.target.node,
            targetHandle: e.target.handle,
            selectable: false,
            deletable: false,
            zIndex: 1,
            markerEnd: { type: MarkerType.ArrowClosed, width: 14, height: 14 },
            style: { strokeWidth: 1.25, strokeDasharray: '4 3' },
          }));
        }),
      );
  }, [definition, report, openInstances, pkg]);

  // ---- canvas events -----------------------------------------------------------------------------------------------
  const onNodesChange = useCallback(
    (changes) => {
      const dims = {};
      changes.forEach((c) => {
        if (c.type === 'dimensions' && c.dimensions) dims[c.id] = c.dimensions;
        if (c.type === 'position' && c.position) {
          const position = shifts[c.id] ? { ...c.position, y: c.position.y - shifts[c.id] } : c.position;
          replace((p) => moveNode(p, c.id, position));
        }
        if (c.type === 'select') {
          setSelected((s) => (c.selected ? (s.includes(c.id) ? s : [...s, c.id]) : s.filter((x) => x !== c.id)));
        }
      });
      if (Object.keys(dims).length) setMeasured((m) => ({ ...m, ...dims }));
    },
    [replace, shifts],
  );

  const onEdgesChange = useCallback(() => {}, []);

  const remove = useCallback(
    (nodeIds, edgeIds = []) => {
      commit((p) => removeElements(p, nodeIds, edgeIds));
      setSelected((s) => s.filter((x) => !nodeIds.includes(x)));
    },
    [commit],
  );

  const sourceExample = useCallback(
    (src) => {
      const e = parseEndpoint(src);
      if (!e || !report) return null;
      if (e.node === GRAPH_IN) return report.inputs?.[e.port]?.example || null;
      return report.nodes?.[e.node]?.outputs?.[e.port]?.example || null;
    },
    [report],
  );

  const onConnect = useCallback(
    (conn) => {
      const src = conn.source.startsWith(`${GRAPH_IN}:`) ? conn.source : `${conn.source}:${conn.sourceHandle}`;
      const dst = conn.target.startsWith(`${GRAPH_OUT}:`) ? conn.target : `${conn.target}:${conn.targetHandle}`;
      const example = sourceExample(src);
      commit((p) => {
        let next = connect(p, src, dst);
        // Fill parameters that follow the incoming shape (x-infer-from) unless the user changed them.
        const node = editingDefinition(next).nodes.find((n) => n.id === conn.target);
        const schema = node && studioCatalog?.byId[node.op]?.params_schema;
        if (node && schema && example) {
          Object.entries(schema.properties).forEach(([name, prop]) => {
            const [port, axisText] = (prop['x-infer-from'] || '').split(':');
            if (port !== conn.targetHandle) return;
            const axis = Number(axisText);
            const value = example[axis < 0 ? example.length + axis : axis];
            const current = node.params?.[name];
            if (typeof value === 'number' && (current === undefined || current === prop['x-suggested'])) {
              next = setParam(next, node.id, name, value);
            }
          });
        }
        return next;
      });
    },
    [commit, sourceExample, studioCatalog],
  );

  const addAt = useCallback(
    (componentId, position) => {
      const manifest = studioCatalog?.byId[componentId];
      if (!manifest) return;
      let created = null;
      commit((p) => {
        const result = addNode(p, manifest, position);
        created = result.id;
        return result.pkg;
      });
      if (created) setSelection(created);
    },
    [studioCatalog, commit, setSelection],
  );

  const centerPosition = useCallback(() => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    return flow.screenToFlowPosition({ x: rect.left + rect.width / 2, y: rect.top + rect.height / 3 });
  }, [flow]);

  const onDrop = useCallback(
    (e) => {
      e.preventDefault();
      const id = e.dataTransfer.getData(DRAG_TYPE);
      if (id) addAt(id, flow.screenToFlowPosition({ x: e.clientX, y: e.clientY }));
    },
    [addAt, flow],
  );

  const handlers = useMemo(
    () => ({
      setParam: (nodeId, name, value) => commit((p) => setParam(p, nodeId, name, value)),
      renameNode: (oldId, newId) => {
        commit((p) => renameNode(p, oldId, newId));
        setSelection(newId);
      },
      renamePort: (kind, oldName, newName) => {
        commit((p) => renamePort(p, kind, oldName, newName));
        setSelection(`${kind}:${newName}`);
      },
      setInputType: (name, type) => commit((p) => setInputType(p, name, type)),
      setSymbol: (name, example) => commit((p) => setSymbolExample(p, name, example)),
      renameModel: (name) => commit((p) => ({ ...p, name: sanitizeName(name) || p.name })),
      remove: (ids) => remove(ids),
      openDefinition: (name) => showDefinition(name),
      expand: (nodeId) => {
        commit((p) => expandInstance(p, nodeId));
        setSelection(null);
      },
      togglePeek,
      setDefinitionParams: (name, params, rename) => commit((p) => setDefinitionParams(p, name, params, rename)),
    }),
    [commit, remove, setSelection, showDefinition, togglePeek],
  );

  // ---- definitions (model, subgraphs, objective) ----------------------------------------------------------------------

  const groupSelection = () => {
    const ids = selected.filter((id) => definition.nodes.some((n) => n.id === id));
    if (!ids.length) return;
    const types = Object.fromEntries((report?.edges || []).map((e) => [`${e.src}->${e.dst}`, e.type]));
    let created = null;
    commit((p) => {
      const r = groupIntoSubgraph(p, ids, types);
      created = r;
      return r.pkg;
    });
    if (created?.instance) {
      setSelection(created.instance);
      setToast({ severity: 'success', text: `Grouped ${ids.length} node(s) into subgraph ${created.name}` });
    }
  };

  const openObjective = () => {
    const main = pkg.definitions[mainDefinitionName(pkg)];
    const firstOut = main.outputs[0]?.name;
    const outType = isMain && firstOut ? report?.outputs?.[firstOut] : null;
    if (!pkg.submodels?.objective && isMain && !outType) {
      setToast({ severity: 'warning', text: 'Fix the model first: the loss graph is typed from its output' });
      return;
    }
    commit((p) => addObjective(p, outType));
    setSelected([]);
    setTimeout(() => flow.fitView(FIT_VIEW), 50);
  };

  const openDiscriminator = () => {
    const main = pkg.definitions[mainDefinitionName(pkg)];
    const firstOut = main.outputs[0]?.name;
    const outType = isMain && firstOut ? report?.outputs?.[firstOut] : null;
    if (!pkg.submodels?.discriminator && isMain && !outType) {
      setToast({ severity: 'warning', text: 'Fix the model first: the discriminator is typed from its output' });
      return;
    }
    commit((p) => addDiscriminator(p, outType));
    setSelected([]);
    setTimeout(() => flow.fitView(FIT_VIEW), 50);
  };

  const autoLayout = () => {
    const sizes = Object.fromEntries(
      Object.entries(measured).filter(([, m]) => m?.width && m?.height).map(([k, m]) => [k, { width: m.width, height: m.height }]),
    );
    elkLayout(definition, sizes)
      .then((positions) => commit((p) => applyPositions(p, positions)))
      .catch(() => commit(tidyLayout))
      .finally(() => setTimeout(() => flow.fitView(FIT_VIEW), 50));
  };

  // ---- toolbar actions -----------------------------------------------------------------------------------------------
  const loadPackage = (graphId, newPkg) => {
    load({ graphId, pkg: structuredClone(newPkg), dirty: !graphId });
    setSelection(null);
    setDialog(null);
    navigate(graphId ? `/studio/models/${graphId}` : '/studio/models', { replace: true });
    setTimeout(() => flow.fitView(FIT_VIEW), 50);
  };

  const openDialog = (which) => {
    setDialog(which);
    setSaved((s) => ({ ...s, loading: true, error: null }));
    apiService
      .listModelGraphs()
      .then((items) => setSaved({ items, loading: false, error: null }))
      .catch((err) => setSaved({ items: [], loading: false, error: errorText(err) }));
  };

  /** Save the working copy; resolves to the saved graph's summary, or null on failure. */
  const save = async () => {
    if (!doc) return null;
    setSaving(true);
    try {
      const result = doc.graphId
        ? await apiService.saveModelGraph(doc.graphId, doc.pkg)
        : await apiService.createModelGraph(doc.pkg);
      setMeta({ graphId: result.id, dirty: false });
      navigate(`/studio/models/${result.id}`, { replace: true });
      setToast({
        severity: 'success',
        text: result.new_revision ? `Saved ${result.id} (revision ${result.revision_count})` : `Saved ${result.id}`,
      });
      return result;
    } catch (err) {
      setToast({ severity: 'error', text: `Save failed: ${formatSchemaError(err)}` });
      return null;
    } finally {
      setSaving(false);
    }
  };

  // Save, then open the pipeline builder with a training stage for this graph.
  const train = async () => {
    const result = doc.dirty || !doc.graphId ? await save() : { id: doc.graphId };
    if (!result) return;
    setBuilderPrefill('training', { model_type: 'graph', model_graph: result.id });
    navigate('/dashboard');
  };

  // Save, then download the standalone project (model, plain PyTorch training, self-test; d12 §9).
  const exportProject = async () => {
    const result = doc.dirty || !doc.graphId ? await save() : { id: doc.graphId };
    if (!result) return;
    try {
      const blob = await apiService.exportModelGraphProject(result.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${pkg?.name || 'model'}.zip`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      let text = errorText(err);
      if (err instanceof Blob) {
        const body = await err.text();
        try {
          text = JSON.parse(body).detail || body;
        } catch {
          text = body;
        }
      }
      setToast({ severity: 'error', text: `Export failed: ${text}` });
    }
  };

  const runDryRun = () => {
    const runKey = key;
    setDryRunState({ key: runKey, result: null, running: true });
    apiService
      .validateModelGraph(pkg, { dryRun: true })
      .then((r) =>
        setDryRunState({ key: runKey, running: false, result: r.dry_run || { ok: false, error: 'Graph is not valid' } }),
      )
      .catch((err) => setDryRunState({ key: runKey, running: false, result: { ok: false, error: errorText(err) } }));
  };

  // ---- render --------------------------------------------------------------------------------------------------------
  if (loadError) {
    return (
      <Alert
        severity="error"
        action={
          <Button color="inherit" size="small" onClick={() => setReloadTick((t) => t + 1)}>
            Retry
          </Button>
        }
      >
        Could not load the component catalog: {loadError}
      </Alert>
    );
  }
  if (!studioCatalog || !pkg || !definition) {
    return (
      <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', p: 2 }}>
        <CircularProgress size={18} /> <Typography>Loading Model Studio…</Typography>
      </Box>
    );
  }

  const summary = report?.summary;
  const status = validating ? (
    <Chip size="small" label="checking…" />
  ) : report?.valid ? (
    <Chip size="small" color="success" label="valid" />
  ) : (
    <Chip size="small" color="error" label={`${report?.counts?.errors ?? '?'} error(s)`} onClick={() => setTab('problems')} />
  );

  const focusNode = (id) => {
    setSelection(id);
    const n = nodes.find((x) => x.id === id);
    if (n) flow.setCenter(n.position.x + 90, n.position.y + 30, { zoom: 1, duration: 300 });
  };
  const onFix = (op) => commit((p) => applyFix(p, op, studioCatalog));
  const viewCtx = {
    pkg, graphId: doc.graphId, catalog: studioCatalog, report, validating, definition, defName, selection,
    onSelect: focusNode, onFix, onLoad: loadPackage, onExport: exportProject, onReplace: (next) => commit(() => next), onOpenDefinition: showDefinition,
  };

  return (
    <Box sx={{ height: 'calc(100vh - 112px)', display: 'flex', flexDirection: 'column', gap: 1, minHeight: 480 }}>
      <ToolbarActions>
          <Tooltip title="New from template">
            <Button size="small" startIcon={<NoteAdd />} onClick={() => openDialog('templates')}>
              New
            </Button>
          </Tooltip>
          <Button size="small" startIcon={<FolderOpen />} onClick={() => openDialog('saved')}>
            Open
          </Button>
          <Button size="small" startIcon={<ImportIcon />} onClick={() => navigate(doc.graphId ? `/studio/import?graph=${encodeURIComponent(doc.graphId)}` : '/studio/import')}>
            Import
          </Button>
          <Tooltip title={report?.valid ? 'Save and download a standalone PyTorch project (model, training loop, tests)' : 'Fix the errors first'}>
            <span>
              <Button size="small" startIcon={<Download />} onClick={exportProject} disabled={saving || !report?.valid}>
                Export
              </Button>
            </span>
          </Tooltip>
          <Button
            size="small"
            variant="contained"
            startIcon={saving ? <CircularProgress size={14} color="inherit" /> : <Save />}
            onClick={save}
            disabled={saving}
          >
            Save
          </Button>
          <Tooltip title={!isMain ? 'Switch to the model to train it' : report?.valid ? 'Save and add a training step for this graph in the pipeline builder' : 'Fix the errors first'}>
            <span>
              <Button size="small" startIcon={<PlayArrow />} onClick={train} disabled={saving || !isMain || !report?.valid}>
                Train
              </Button>
            </span>
          </Tooltip>
      </ToolbarActions>
      <Paper variant="outlined" sx={{ px: 1, py: 0.5, display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
        <AccountTree color="primary" sx={{ mr: 0.5 }} />
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mr: 1 }} data-testid="model-name">
          {pkg.name}
        </Typography>
        <Typography variant="caption" sx={{ color: 'text.secondary', mr: 1 }}>
          {doc.graphId ? doc.graphId : 'not saved'}
          {doc.dirty ? ' · unsaved changes' : ''}
        </Typography>
        {status}
        {summary && (
          <Typography variant="caption" sx={{ color: 'text.secondary', ml: 1 }}>
            {summary.parameters.toLocaleString()} parameters
          </Typography>
        )}
        <Box sx={{ flex: 1 }} />
        <StudioViews ctx={viewCtx} />
        <TextField
          select
          size="small"
          label="Editing"
          value={defName}
          onChange={(e) => showDefinition(e.target.value)}
          sx={{ minWidth: 170 }}
          slotProps={{ htmlInput: { 'data-testid': 'definition-select' } }}
        >
          {Object.keys(pkg.definitions).map((name) => {
            const role = definitionRole(pkg, name);
            return (
              <MenuItem key={name} value={name}>
                {name}
                {role === 'model' ? ' (model)' : role === 'objective' ? ' (loss)' : role ? ` (${role})` : ' (subgraph)'}
              </MenuItem>
            );
          })}
        </TextField>
        <Tooltip title="Move the selected nodes into a reusable subgraph (Shift-drag or Ctrl-click to select several)">
          <span>
            <Button
              size="small"
              startIcon={<GroupWork />}
              onClick={groupSelection}
              disabled={!selected.some((id) => definition.nodes.some((n) => n.id === id))}
            >
              Group
            </Button>
          </span>
        </Tooltip>
        <Tooltip title={pkg.submodels?.objective ? 'Edit the loss graph used for training' : 'Add a loss graph used for training (otherwise cross-entropy or MSE)'}>
          <Button size="small" startIcon={<Flag />} onClick={openObjective}>
            Loss
          </Button>
        </Tooltip>
        <Tooltip
          title={
            pkg.submodels?.discriminator
              ? 'Edit the GAN discriminator'
              : 'Add a GAN discriminator: train with the task "GAN" and this graph becomes the generator'
          }
        >
          <Button size="small" startIcon={<CompareArrows />} onClick={openDiscriminator}>
            Discriminator
          </Button>
        </Tooltip>
        <Divider orientation="vertical" flexItem sx={{ mx: 0.5 }} />
        <Tooltip title="Undo (Ctrl+Z)">
          <span>
            <IconButton size="small" onClick={undo} disabled={!canUndo}>
              <Undo fontSize="small" />
            </IconButton>
          </span>
        </Tooltip>
        <Tooltip title="Redo (Ctrl+Shift+Z)">
          <span>
            <IconButton size="small" onClick={redo} disabled={!canRedo}>
              <Redo fontSize="small" />
            </IconButton>
          </span>
        </Tooltip>
        <Tooltip title="Automatic layout (ELK)">
          <IconButton size="small" onClick={autoLayout} data-testid="auto-layout">
            <AccountTree fontSize="small" />
          </IconButton>
        </Tooltip>
        <Tooltip title="Fit view">
          <IconButton size="small" onClick={() => flow.fitView(FIT_VIEW)}>
            <CenterFocusStrong fontSize="small" />
          </IconButton>
        </Tooltip>
      </Paper>

      <Box sx={{ flex: 1, display: 'grid', gridTemplateColumns: '220px 1fr 320px', gap: 1, minHeight: 0 }}>
        <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
          <Palette
            catalog={studioCatalog}
            onAdd={(id) => addAt(id, centerPosition())}
            onAddPort={(kind) => {
              let created = null;
              commit((p) => {
                const r = addGraphPort(p, kind, centerPosition());
                created = r.id;
                return r.pkg;
              });
              if (created) setSelection(created);
            }}
          />
        </Paper>

        <Box sx={{ display: 'grid', gridTemplateRows: '1fr 220px', gap: 1, minHeight: 0 }}>
          <Paper
            variant="outlined"
            ref={canvasRef}
            sx={{ minHeight: 0, overflow: 'hidden' }}
            onDragOver={(e) => {
              e.preventDefault();
              e.dataTransfer.dropEffect = 'move';
            }}
            onDrop={onDrop}
            data-testid="model-canvas"
          >
            <ReactFlow
              nodes={nodes}
              edges={edges}
              nodeTypes={nodeTypes}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onNodeDragStart={beginGesture}
              onNodeDragStop={endGesture}
              onNodesDelete={(deleted) => remove(deleted.map((n) => n.id))}
              onEdgesDelete={(deleted) => remove([], deleted.map((e) => e.id))}
              onPaneClick={() => setSelection(null)}
              multiSelectionKeyCode={['Control', 'Meta']}
              deleteKeyCode={['Delete', 'Backspace']}
              fitView
              fitViewOptions={FIT_VIEW}
              minZoom={0.1}
              proOptions={{ hideAttribution: true }}
            >
              <Background gap={16} />
              <MiniMap pannable zoomable nodeStrokeWidth={3} />
              <Controls showInteractive={false} />
            </ReactFlow>
          </Paper>
          <Paper variant="outlined" sx={{ minHeight: 0, overflow: 'hidden' }}>
            <BottomPanel
              tab={tab}
              onTab={setTab}
              report={report}
              validating={validating}
              targetSchema={isMain ? catalog?.target : null}
              target={target}
              onTarget={setTarget}
              code={codeState.key === key ? codeState.code : null}
              codeError={codeError}
              codeLoading={codeLoading}
              dryRun={{
                result: dryRunState.key === key ? dryRunState.result : null,
                running: dryRunState.running,
                run: runDryRun,
              }}
              onSelect={focusNode}
              onFix={onFix}
            />
          </Paper>
        </Box>

        <Paper variant="outlined" sx={{ minHeight: 0, overflowY: 'auto' }}>
          <Inspector
            pkg={pkg}
            definition={definition}
            selection={selection}
            multiple={selected.length > 1 ? selected.length : 0}
            catalog={studioCatalog}
            report={report}
            handlers={handlers}
            openInstances={openInstances}
          />
        </Paper>
      </Box>

      {dialog && (
        <GraphDialog
          open
          initialTab={dialog}
          templates={templates}
          saved={saved.items}
          savedLoading={saved.loading}
          savedError={saved.error}
          onClose={() => setDialog(null)}
          onTemplate={(t) => loadPackage(null, t.package)}
          onOpen={(id) =>
            apiService
              .getModelGraph(id)
              .then((g) => loadPackage(g.id, g.package))
              .catch((err) => setToast({ severity: 'error', text: errorText(err) }))
          }
          onDelete={(id) =>
            apiService
              .deleteModelGraph(id)
              .then(() => {
                setSaved((s) => ({ ...s, items: s.items.filter((g) => g.id !== id) }));
                if (doc.graphId === id) setMeta({ graphId: null, dirty: true });
              })
              .catch((err) => setToast({ severity: 'error', text: errorText(err) }))
          }
        />
      )}
      <Snackbar open={Boolean(toast)} autoHideDuration={4000} onClose={() => setToast(null)}>
        {toast ? (
          <Alert severity={toast.severity} onClose={() => setToast(null)} variant="filled">
            {toast.text}
          </Alert>
        ) : (
          <span />
        )}
      </Snackbar>
    </Box>
  );
}

/** FastAPI 422 bodies list the failing fields; show the first one readably. */
function formatSchemaError(err) {
  const detail = err?.detail;
  if (Array.isArray(detail) && detail.length) {
    const first = detail[0];
    const where = (first.loc || []).filter((p) => p !== 'body' && p !== 'package').join('.');
    return `${where}: ${first.msg}`;
  }
  return errorText(err);
}

export default function ModelStudio() {
  return (
    <ReactFlowProvider>
      <Studio />
    </ReactFlowProvider>
  );
}
