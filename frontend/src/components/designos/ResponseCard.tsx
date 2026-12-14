"use client";

import { GenerateResponse } from "@/types/generate";

interface Props {
    response: GenerateResponse | null;
}

export default function ResponseCard({
    response,
}: Props) {

    if (!response) return null;

    function handleDownloadHtml() {
        if (!response?.html) return;
        const blob = new Blob([response.html], { type: "text/html;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = `designos-${response.request_id.slice(0, 8)}.html`;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        URL.revokeObjectURL(url);
    }

    return (

        <div className="rounded-xl border overflow-hidden">

            <div className="border-b px-6 py-4 flex justify-between items-center bg-slate-50 gap-4 flex-wrap">
                <div>
                    <h2 className="text-xl font-bold">
                        Deck Generated Successfully
                    </h2>

                    <p className="text-sm text-gray-500 mt-1">
                        Request ID : {response.request_id}
                    </p>
                </div>
                
                <div className="flex items-center gap-3">
                    <button
                        type="button"
                        onClick={handleDownloadHtml}
                        className="px-4 py-2 border border-slate-300 bg-white text-slate-800 rounded-lg hover:bg-slate-100 transition-colors font-medium"
                    >
                        Download HTML
                    </button>
                    <a 
                        href="/preview" 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors font-medium"
                    >
                        Open Live Preview
                    </a>
                </div>
            </div>

        </div>

    );

}