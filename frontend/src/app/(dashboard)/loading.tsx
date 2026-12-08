export default function Loading() {

    return (
        <main className="min-h-screen bg-slate-100 p-6 md:p-10">

            <div
            role="status"
            className="mb-8 text-slate-500"
            >
                Loading dashboard...
            </div>

            <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">

                {Array.from({ length: 6 }).map((_, index) => (

                    <div
                    key={index}
                    className="h-36 animate-pulse rounded-xl bg-slate-200"
                    />
                ))}
            </div>
        </main>
    );
}