type StatCardProps = {
    title: string;
    value: number;
    description: string;
    variant?: "default" | "danger" | "success";
};

export default function StatCard({
    title,
    value,
    description,
    variant = "default",
}: StatCardProps) {

    const valueColor = {
        default: "text-state-900",
        danger: "text-red-600",
        success: "text-emerald-600",
    }[variant];

    return (
        <article className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">

            <h2 className="text-sm font-medium text-slate-500">
                {title}
            </h2>

            <p className={`mt-3 text-3xl font-semibold ${valueColor}`}>
                {value}
            </p>

            <p className="mt-2 text-xs text-slate-500">
                {description}
            </p>
        </article>

    );
}