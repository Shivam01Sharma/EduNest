"use client";

import { useEffect, useRef, useState } from "react";
import { Close } from "./icons";

/** A page that slides in from the right, over the one being read. Escape or a click outside closes it. */
export function SidePanel({ open, name, children }: { open: React.ReactNode; name: string; children: React.ReactNode }) {
  const [shown, setShown] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (shown) dialog.current?.showModal();
  }, [shown]);
  const close = () => dialog.current?.close();
  return (
    <>
      <button type="button" className="button-quiet" onClick={() => setShown(true)}>{open}</button>
      {shown && (
        <dialog
          ref={dialog}
          aria-label={name}
          onClose={() => setShown(false)}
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
      )}
    </>
  );
}
