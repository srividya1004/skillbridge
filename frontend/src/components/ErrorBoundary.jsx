import { Component } from "react";
import Button from "./Button";

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-[var(--sb-bg)] p-6">
          <div className="sb-surface max-w-md rounded-2xl p-6 text-center">
            <h2 className="text-lg font-bold text-[var(--sb-text)]">Something went wrong</h2>
            <p className="mt-2 text-sm text-[var(--sb-text-muted)]">
              An unexpected UI error occurred. Reloading the page usually resolves this.
            </p>
            <Button className="mt-4" onClick={() => window.location.reload()}>
              Reload page
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
