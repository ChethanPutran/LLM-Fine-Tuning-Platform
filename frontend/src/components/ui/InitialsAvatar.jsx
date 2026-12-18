// A small (round or rounded-square) avatar with a person's initials; its colour follows the id, so a person keeps one colour everywhere.
import { Avatar } from '@mui/material';

const COLORS = ['primary.main', 'secondary.main', 'orange.main', 'success.main', 'info.dark', 'error.dark', 'text.secondary'];

const initials = (name, twoLetters) => {
  const words = String(name || '?').split(/[\s._-]+/).filter(Boolean);
  // `twoLetters`: a one-word name gives its first two letters ("Chethan" -> "CH"), as the admin designs show.
  if (twoLetters && words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return words.slice(0, 2).map((w) => w[0].toUpperCase()).join('') || '?';
};

const colorOf = (key) => {
  let h = 0;
  for (const ch of String(key || '')) h = (h * 31 + ch.charCodeAt(0)) % 9973;
  return COLORS[h % COLORS.length];
};

export default function InitialsAvatar({ name, id, size = 24, muted = false, variant = 'circular', twoLetters = false }) {
  return (
    <Avatar
      aria-hidden
      variant={variant}
      sx={{
        width: size, height: size, fontSize: Math.round(size * 0.4), fontWeight: 700,
        bgcolor: muted ? 'text.disabled' : colorOf(id || name), color: 'common.white',
      }}
    >
      {initials(name, twoLetters)}
    </Avatar>
  );
}
