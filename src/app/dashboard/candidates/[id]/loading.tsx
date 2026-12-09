import RecruiterLayout from "@/components/layouts/RecruiterLayout";
import Card from "@/components/ui/Card";

export default function CandidateScoreLoading() {
  return (
    <RecruiterLayout>
      <div className="mx-auto max-w-5xl space-y-6 animate-pulse">
        <div className="h-5 w-36 rounded bg-neutral-200" />
        <div className="h-10 w-full rounded-xl bg-blue-50" />
        <div className="space-y-2">
          <div className="h-4 w-40 rounded bg-neutral-200" />
          <div className="h-8 w-64 rounded bg-neutral-200" />
        </div>
        <Card className="border-neutral-200 bg-white p-6">
          <div className="h-20 w-full rounded bg-neutral-100" />
        </Card>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card className="border-neutral-200 bg-white p-6">
            <div className="h-48 w-full rounded bg-neutral-100" />
          </Card>
          <Card className="border-neutral-200 bg-white p-6">
            <div className="h-48 w-full rounded bg-neutral-100" />
          </Card>
        </div>
      </div>
    </RecruiterLayout>
  );
}
