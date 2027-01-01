export default function Loading() {
  return (
    <main id="main" className="px-5 py-8 sm:px-10 lg:py-12">
      <h1 className="mt-7 text-4xl sm:text-5xl">Early Bell</h1>
      <p role="status" data-testid="waiting" className="mt-4 text-lg leading-8 text-soft">
        Reading the register
      </p>
      <div aria-hidden="true" className="mt-10 max-w-6xl border-t border-ink">
        {[1, 2, 3, 4].map((line) => (
          <div key={line} className="flex h-36 border-b border-rule">
            <div className="w-11 border-r-2 border-margin sm:w-18" />
            <div className="ml-8 mt-7 h-6 w-48 max-w-1/2 bg-rule" />
          </div>
        ))}
      </div>
    </main>
  );
}
