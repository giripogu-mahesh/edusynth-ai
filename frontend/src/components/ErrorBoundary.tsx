import { Component, type ErrorInfo, type ReactNode } from 'react';

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Uncaught error inside ErrorBoundary:', error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="glass-card" style={{ 
          padding: '2rem', 
          margin: '2rem auto', 
          maxWidth: '600px', 
          border: '1px solid rgba(239, 68, 68, 0.2)', 
          backgroundColor: 'rgba(239, 68, 68, 0.05)', 
          color: '#f87171',
          textAlign: 'center',
          borderRadius: 'var(--radius-lg)'
        }}>
          <h2 style={{ marginBottom: '1rem', fontWeight: 700 }}>Application Error</h2>
          <p style={{ 
            fontSize: '0.9rem', 
            color: 'var(--text-primary)', 
            marginBottom: '1.5rem', 
            fontFamily: 'monospace', 
            whiteSpace: 'pre-wrap',
            textAlign: 'left',
            padding: '1rem',
            background: 'rgba(0,0,0,0.2)',
            borderRadius: 'var(--radius-sm)',
            border: '1px solid var(--border-color)'
          }}>
            {this.state.error?.stack || this.state.error?.toString()}
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
            <button 
              className="btn btn-secondary" 
              onClick={() => this.setState({ hasError: false, error: null })}
            >
              Try Again
            </button>
            <button 
              className="btn btn-primary" 
              onClick={() => window.location.reload()}
            >
              Reload App
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
