// The "Workspace settings" list pane shared by the admin screens.
import LinkListPane from './ui/LinkListPane';
import { WORKSPACE_SETTINGS, WORKSPACE_SETTINGS_MORE } from '../navigation/sections';

export default function WorkspaceSettingsPane({ active }) {
  return <LinkListPane title="Workspace settings" items={WORKSPACE_SETTINGS} moreItems={WORKSPACE_SETTINGS_MORE} activeId={active} />;
}
