// A group of settings: a shared Panel with the group's title (icon kept small, in the title row).
import { Box, Typography } from '@mui/material';
import { Panel } from '../../../components/ui';

export const SettingCard = ({ title, icon, description, children }) => (
  <Panel
    sx={{ mb: 2 }}
    title={(
      <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 1, '& svg': { fontSize: 16, color: 'primary.main' } }}>
        {icon}
        {title}
      </Box>
    )}
    bodySx={{ pt: 1 }}
  >
    {description && (
      <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 0, mb: 1.5 }}>{description}</Typography>
    )}
    {children}
  </Panel>
);
