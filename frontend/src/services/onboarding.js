// When the first-run page (/welcome, d21 "Onboarding") opens by itself: on the projects home, while the user has no
// project of their own yet (GET /onboarding step "create_project" not done), once per browser session, until they
// skip it. Skipping is remembered per user in this browser (ISS-0130). The page stays reachable from the project
// menu and the command palette.
const DISMISSED_KEY = 'modelwright.onboarding.dismissed';
const SHOWN_KEY = 'modelwright.onboarding.shown';

// The user the choice belongs to (GET /auth/me); without sign-in everyone is the local user.
export const onboardingUser = (me) => me?.user_id || me?.subject || 'local';

const dismissedUsers = (storage) => {
  try {
    const list = JSON.parse(storage.getItem(DISMISSED_KEY) || '[]');
    return Array.isArray(list) ? list : [];
  } catch {
    return [];
  }
};

/** Whether `user` skipped the first-run page in this browser. */
export const isOnboardingDismissed = (user, storage = window.localStorage) => dismissedUsers(storage).includes(user);

/** Remember that `user` skipped the first-run page. */
export function dismissOnboarding(user, storage = window.localStorage) {
  try {
    const users = dismissedUsers(storage);
    if (!users.includes(user)) storage.setItem(DISMISSED_KEY, JSON.stringify([...users, user]));
  } catch {
    /* storage disabled: the page opens again next session */
  }
}

/** Whether the projects home should open the first-run page now, for a checklist from GET /onboarding. */
export function shouldOpenOnboarding(checklist, { dismissed, shownThisSession }) {
  if (dismissed || shownThisSession || !checklist?.steps) return false;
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
