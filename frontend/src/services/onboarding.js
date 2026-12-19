// When the first-run page (/welcome, d21 "Onboarding") opens by itself: on the projects home, while the user has no
// project of their own yet (GET /onboarding step "create_project" not done), once per browser session, until they
// skip it. Skipping is stored on the server per user (POST /onboarding/dismiss, the checklist's `dismissed`), so it
// holds in every browser (ISS-0130). The page stays reachable from the project menu and the command palette.
const SHOWN_KEY = 'modelwright.onboarding.shown';

/** Whether the projects home should open the first-run page now, for a checklist from GET /onboarding. */
export function shouldOpenOnboarding(checklist, { shownThisSession }) {
  if (shownThisSession || !checklist?.steps || checklist.dismissed) return false;
  const create = checklist.steps.find((s) => s.id === 'create_project');
  return Boolean(create && !create.done);
}

/** Whether the page already opened by itself in this browser session. */
export function wasShownThisSession(storage = window.sessionStorage) {
  try {
    return storage.getItem(SHOWN_KEY) === '1';
  } catch {
    return true; // storage disabled: never open it by itself, so nobody is sent there twice
  }
}

/** Note that the page opened by itself in this browser session. */
export function markShownThisSession(storage = window.sessionStorage) {
  try {
    storage.setItem(SHOWN_KEY, '1');
  } catch {
    /* storage disabled: wasShownThisSession already answers true */
  }
}
