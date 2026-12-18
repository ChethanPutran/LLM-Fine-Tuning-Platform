// One dashboard section; the sidebar picks which (?tab=), so there is no tab strip above it.
export const TabPanel = ({ children, value, index, ...rest }) => (
  <div role="tabpanel" hidden={value !== index} {...rest}>
    {value === index && children}
  </div>
);
