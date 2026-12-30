import { Component, Fragment, type ReactNode } from "react";

/** Keeps a part of the page that cannot be drawn from taking the map with it (M312): the card, the search box, and
 * inside the search box its lists of results and of things to explore. This is not a way to show a card with
 * something missing: the build, verify and the site test are what keep such a card from being published
 * (docs/engineering.md §3), and a reader that meets one throws. It is for the day one gets through all the same: the
 * reader sees a plain line with what could not be shown, and the rest of the atlas goes on working.
 *
 * `name`: what is inside, in the reader's language. `resetKey`: what is being shown (a card's id; the search text and
 * scope), shown with the line; when it changes, what is inside is tried afresh. `retry`: the words of a button that
 * tries again as it is, for a part whose key the reader cannot change once it has failed (the search box itself,
 * which holds its own text). */
type Props = { name: string; resetKey: string; retry?: string; children: ReactNode };
type State = { failed: boolean; key: string; attempt: number };

export class ErrorBoundary extends Component<Props, State> {
  state: State = { failed: false, key: this.props.resetKey, attempt: 0 };

  static getDerivedStateFromProps(props: Props, state: State): Partial<State> | null {
    return props.resetKey === state.key ? null : { failed: false, key: props.resetKey };
  }

  static getDerivedStateFromError(): Partial<State> {
    return { failed: true };
  }

  componentDidCatch(error: unknown) {
    console.error(`${this.props.name} (${this.props.resetKey})`, error);
  }

  render() {
    if (!this.state.failed) return <Fragment key={this.state.attempt}>{this.props.children}</Fragment>;
    return (
      <div role="alert" className="glass pointer-events-auto flex items-center gap-2 rounded-2xl px-4 py-3 text-[13px] text-muted">
        <span className="min-w-0 flex-1">
          {this.props.name} <span className="font-mono text-[12px] text-faint">{this.props.resetKey}</span>
        </span>
        {this.props.retry && (
          <button onClick={() => this.setState((s) => ({ failed: false, attempt: s.attempt + 1 }))} className="shrink-0 rounded-lg px-2 py-1 text-ink hover:bg-hover">
            {this.props.retry}
          </button>
        )}
      </div>
    );
  }
}
