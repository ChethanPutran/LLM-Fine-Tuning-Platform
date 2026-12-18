// Pages put their actions in the window toolbar (52 px, next to the title) instead of a header of their own.
// Navigation owns the toolbar and provides its slot; <ToolbarActions> renders its children there.
import { useContext } from 'react';
import { createPortal } from 'react-dom';
import { ToolbarSlotContext } from './toolbarSlot';

export default function ToolbarActions({ children }) {
  const slot = useContext(ToolbarSlotContext);
  return slot ? createPortal(children, slot) : null;
}
