// Presence helpers of the live co-editing room (d21 "CoEditing"); the views are in LivePresence.jsx.

/** A participant's presence colour (theme palette slot). */
export const presenceColour = (theme, user) => {
  const colours = theme.palette.graph.presence;
  return colours[(user?.color ?? 0) % colours.length];
};

/** Others in the room by the uid of the node they are on: `{tag, color}` for the node's border and name tag. */
export function nodePresence(room, theme) {
  const out = {};
  (room?.participants || []).filter((p) => !p.you && p.node_uid).forEach((p) => {
    out[p.node_uid] = { tag: p.editing ? `${p.user.name} editing` : p.user.name, color: presenceColour(theme, p.user) };
  });
  return out;
}
