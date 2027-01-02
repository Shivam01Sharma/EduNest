"use client";

import { useEffect, useLayoutEffect, useRef } from "react";

const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

/**
 * Lets a part of the page arrive when the reader reaches it. Only what is still below the screen is
 * held back, so nothing already in view disappears, and without JavaScript everything is shown.
 */
export function Reveal({ className, children }: { className?: string; children: React.ReactNode }) {
  const box = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const part = box.current!;
    if (still() || part.getBoundingClientRect().top < innerHeight) return;
    part.dataset.seen = "no";
    const watch = new IntersectionObserver(
      ([entry]) => {
        if (!entry!.isIntersecting) return;
        part.dataset.seen = "yes";
        watch.disconnect();
      },
      // Everything above the screen counts as reached, so a jump down the page leaves nothing hidden.
      { rootMargin: "100000px 0px -8% 0px" },
    );
    watch.observe(part);
    return () => watch.disconnect();
  }, []);
  return <div ref={box} className={className}>{children}</div>;
}

/**
 * The mark behind the chosen item of a list. It slides when the choice changes. Put it first inside a
 * positioned list; an item is chosen by `aria-current` or by a checked radio button. Until it has
 * measured the list, the items show the choice themselves.
 */
export function Glider({ className }: { className: string }) {
  const mark = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const own = mark.current!;
    const list = own.parentElement!;
    const place = () => {
      const item = list.querySelector<HTMLElement>(":scope > [aria-current], :scope > :has(> :checked)");
      own.hidden = !item;
      if (!item) return;
      own.style.width = `${item.offsetWidth}px`;
      own.style.height = `${item.offsetHeight}px`;
      own.style.transform = `translate(${item.offsetLeft}px, ${item.offsetTop}px)`;
      list.dataset.glides = "";
    };
    place();
    // The first place is taken at once; only later changes slide.
    const ready = requestAnimationFrame(() => {
      own.style.transition = "transform 250ms var(--ease-page), width 250ms var(--ease-page), height 250ms";
    });
    const sizes = new ResizeObserver(place);
    sizes.observe(list);
    const choices = new MutationObserver(place);
    choices.observe(list, { subtree: true, childList: true, attributeFilter: ["aria-current"] });
    list.addEventListener("change", place);
    return () => {
      cancelAnimationFrame(ready);
      sizes.disconnect();
      choices.disconnect();
      list.removeEventListener("change", place);
    };
  }, []);
  return <span ref={mark} hidden aria-hidden="true" className={`absolute top-0 left-0 ${className}`} />;
}
