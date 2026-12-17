// App-wide error boundary: last line of defence against a blank screen.
import React from 'react';
import { clearPersistentState } from './hooks/usePersistentState';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: 24, fontFamily: 'system-ui, sans-serif', maxWidth: 760 }}>
          <h2 style={{ color: '#b91c1c' }}>Something went wrong while showing this page</h2>
          <pre style={{ whiteSpace: 'pre-wrap', background: '#f3f4f6', padding: 12, borderRadius: 6 }}>
            {this.state.error?.toString()}
          </pre>
          <p>Your pipeline is saved in this browser. Try reloading; if the error comes back,
            reset the saved view (this clears the locally saved builder state only).</p>
          <button onClick={() => window.location.reload()} style={{ marginRight: 8 }}>Reload</button>
          <button
            onClick={() => {
              clearPersistentState();
              window.location.reload();
            }}
          >
            Reset saved view and reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default ErrorBoundary;
