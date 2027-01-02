"use client";

import { useEffect, useRef, useState } from "react";
import { Close } from "./icons";

/** A page that slides in from the right, over the one being read. Escape or a click outside closes it. */
export function Panel({ name, onClose, children }: { name: string; onClose: () => void; children: React.ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => dialog.current?.showModal(), []);
  const close = () => dialog.current?.close();
  return (
    <dialog
      ref={dialog}
      aria-label={name}
      onClose={onClose}
      onClick={(event) => event.target === dialog.current && close()}
      className="m-0 ml-auto h-dvh max-h-none w-full max-w-xl animate-slide border-t-4 border-accent bg-sheet text-ink shadow-2xl"
    >
      <div className="relative px-5 py-8 sm:px-10">
        <button
          type="button"
          onClick={close}
          aria-label="Close"
          className="absolute top-4 right-4 grid size-11 place-items-center rounded-full transition-colors hover:bg-accent-wash"
        >
          <Close className="size-5" />
        </button>
        {children}
      </div>
    </dialog>
  );
}

/** A panel with the button that opens it. `look` replaces the quiet button, for a picture or a sheet. */
export function SidePanel({ open, name, look = "button-quiet", children }: { open: React.ReactNode; name: string; look?: string; children: React.ReactNode }) {
  const [shown, setShown] = useState(false);
  return (
    <>
      <button type="button" className={look} onClick={() => setShown(true)}>{open}</button>
      {shown && <Panel name={name} onClose={() => setShown(false)}>{children}</Panel>}
    </>
  );
}
