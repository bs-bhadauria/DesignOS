"use client";

import { useSyncExternalStore } from "react";

const emptySubscribe = () => () => {};

export default function PreviewPage() {
  const htmlContent = useSyncExternalStore(
    emptySubscribe,
    () =>
      localStorage.getItem("previewHtml") ||
      "<div style='padding: 20px; color: white;'>No preview available. Please generate a deck first.</div>",
    () => null
  );

  if (htmlContent === null) {
    return <div className="min-h-screen bg-slate-950 flex items-center justify-center text-white">Loading preview...</div>;
  }

  return (
    <iframe
      title="Generated Document Preview"
      srcDoc={htmlContent}
      sandbox="allow-scripts"
      className="w-full h-screen border-none bg-slate-950"
    />
  );
}
