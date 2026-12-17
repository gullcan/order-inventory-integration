"use client";

export default function ErrorPage({
    reset,
}: {
    error: Error & {digest?: string };
    reset: () => void;
}) {

    return (
        <main className="flex min-h-screen items-center justify-center bg-slate-100 p-6">

            <section className="max-w-md rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">

            <h1 className="text-2xl font-semibold text-slate-900">
                Dashboard unavailable
            </h1>

            <p className="mt-3 text-slate-500">
                Unable to retrieve dashboard information.
                Please try again.
            </p>

            <button
                onClick={() => reset()}
                className="mt-6 rounded-lg bg-indigo-600 px-5 py-3 font-medium text-white hover:bg-indigo-700"
                >
                    Try again
                </button>
            </section>
        </main>
    );
}
