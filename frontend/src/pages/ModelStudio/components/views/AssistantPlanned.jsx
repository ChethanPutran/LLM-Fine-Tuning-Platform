// The Assistant view until its backend exists (planned, deferred): a panel saying so, with no data.
import { ComingSoon } from '../../../../components/ui';

export default function AssistantPlanned({ onClose }) {
  return <ComingSoon panel title="Assistant" onClose={onClose} />;
}
