export default function Loading() {
  return (
    <main id="main" className="px-5 py-8 sm:px-10 lg:py-12">
      <h1 className="text-4xl sm:text-5xl">Ask</h1>
      <p role="status" data-testid="waiting" className="mt-4 text-lg leading-8 text-soft">
        Opening a fresh page
      </p>
    </main>
  );
}
