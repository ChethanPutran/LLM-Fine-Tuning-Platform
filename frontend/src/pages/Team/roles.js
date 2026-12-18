// A role id as the Team screen shows it: 'developer' -> 'Developer'.
export const roleLabel = (role) => (role ? role[0].toUpperCase() + role.slice(1) : '');
