// Catches a render error in one part of the page so the rest keeps working
// (instead of React unmounting the whole app and leaving a blank screen).

import React from 'react';
import { Alert, Button, Stack, Typography } from '@mui/material';

export class SectionBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error(`[${this.props.name || 'section'}] render error:`, error, info?.componentStack);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <Alert severity="error" sx={{ my: 1 }}>
        <Stack spacing={1}>
          <Typography variant="body2">
            {this.props.name || 'This section'} hit an error and was hidden so the rest of the page keeps working.
          </Typography>
          <Typography variant="caption" component="pre" sx={{ whiteSpace: 'pre-wrap', m: 0 }}>
            {String(this.state.error?.message || this.state.error)}
          </Typography>
          <Stack direction="row" spacing={1}>
            <Button size="small" variant="outlined" onClick={() => this.setState({ error: null })}>
              Try again
            </Button>
            {this.props.onReset && (
              <Button
                size="small"
                color="error"
                onClick={() => {
                  this.props.onReset();
                  this.setState({ error: null });
                }}
              >
                {this.props.resetLabel || 'Reset'}
              </Button>
            )}
          </Stack>
        </Stack>
      </Alert>
    );
  }
}
