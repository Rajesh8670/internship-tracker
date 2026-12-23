export default function UndoToast({ undoAction, onUndo }) {
  return (
    <div className="undo-toast" role="status" aria-live="polite">
      <span className="undo-toast-dot" />
      <span className="undo-toast-copy">
        <strong>Status updated</strong>
        <small>{undoAction.listingTitle} · {undoAction.nextStatus}</small>
      </span>
      <button type="button" onClick={onUndo}>
        Undo
      </button>
    </div>
  );
}
