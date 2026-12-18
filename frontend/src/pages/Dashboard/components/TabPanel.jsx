import { Box } from '@mui/material';

// `pt` is the space above the panel: 3 under a tab strip, 0 where the page has none (the dashboard).
export const TabPanel = ({ children, value, index, pt = 3, ...rest }) => (
  <div role="tabpanel" hidden={value !== index} {...rest}>
    {value === index && <Box sx={{ pt }}>{children}</Box>}
  </div>
);
