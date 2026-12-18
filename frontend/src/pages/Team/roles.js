// A role as the Team screen shows it: the label GET /auth/config gives it ('Editor'), else the id capitalised.
export const roleLabel = (roles, id) => roles.find((r) => r.id === id)?.label || (id ? id[0].toUpperCase() + id.slice(1) : '');
