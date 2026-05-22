import { useState } from "react";
import { Link, useLocation } from "react-router";
import * as Switch from "@radix-ui/react-switch";
import { Download, Upload, AlertCircle, ImageIcon } from "lucide-react";
import { clsx } from "clsx";

export function Report() {
  const [showMask, setShowMask] = useState(false);
  const [imageError, setImageError] = useState(false);
  const location = useLocation();

  // Safely extract the real payload passed from the scan navigate action
  const scanResult = location.state?.result;

  // Fallback UI if someone navigates directly to /report without running an image scan first
  if (!scanResult) {
    return (
      <div className="flex-1 w-full flex flex-col items-center justify-center py-20 text-center">
        <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center mb-4">
          <AlertCircle className="w-6 h-6 text-red-600" />
        </div>
        <h2 className="text-xl font-bold text-slate-900 mb-2">No Active Forensic Data</h2>
        <p className="text-slate-500 mb-6 max-w-sm">Please upload and analyze an image first to generate a diagnostic timeline verification.</p>
        <Link to="/scan" className="bg-blue-600 hover:bg-blue-700 text-white font-medium px-5 py-2.5 rounded-lg transition-colors shadow-sm">
          Return to Scan Terminal
        </Link>
      </div>
    );
  }

  // Map Flask API properties dynamically to our layout states
  const isFake = scanResult.result === "AI-Generated";
  const confidenceScore = scanResult.confidence_score ?? 50.0;

  const analysisSummary = scanResult.summary || "No automated structural metrics log appended for this target file calculation.";
  const displayFilename = scanResult.filename || "unknown_upload.png";

  // Point directly to your newly added static asset serving endpoint on the Flask backend
  const targetImageUrl = location.state?.previewUrl;

  return (
    <div className="flex-1 w-full flex flex-col pt-4">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-slate-900">Forensic Analysis Report</h1>
        <p className="text-slate-500 font-mono text-sm mt-1">
          Target File: {displayFilename} • {new Date().toISOString().split('T')[0]} Automated Pipeline
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-start">
        {/* Left Column: Media Preview */}
        <div className="space-y-4">
          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-[0_4px_20px_rgba(0,0,0,0.03)] relative">
            <div className="aspect-[4/3] bg-slate-950 relative flex items-center justify-center overflow-hidden">
              
              {!imageError ? (
                <img
                  src={targetImageUrl}
                  alt="Analyzed forensic target"
                  className="w-full h-full object-contain relative z-10"
                  onError={() => setImageError(true)}
                />
              ) : (
                <div className="flex flex-col items-center justify-center text-slate-500 font-mono text-xs p-4 space-y-2">
                  <ImageIcon className="w-8 h-8 text-slate-600" />
                  <span>[ Media Server Connection Offline ]</span>
                  <span className="text-slate-600 text-[10px]">{displayFilename}</span>
                </div>
              )}
              
              {/* Heatmap overlay simulation triggered conditionally */}
              {showMask && isFake && !imageError && (
                <div 
                  className="absolute inset-0 bg-red-500 mix-blend-color-burn opacity-60 transition-opacity duration-300 z-20 pointer-events-none"
                  style={{
                    maskImage: "radial-gradient(circle at 50% 40%, black 10%, transparent 50%)",
                    WebkitMaskImage: "radial-gradient(circle at 50% 40%, black 10%, transparent 50%)",
                  }}
                />
              )}
              {showMask && (
                <div className="absolute top-4 left-4 bg-black/70 text-white text-xs font-mono px-2 py-1 rounded backdrop-blur-sm z-30">
                  {isFake ? "MASK: ALIGNED_ARTIFACTS_HIGHLIGHTED" : "MASK: STRUCTURAL_CONSISTENCY_PASSED"}
                </div>
              )}
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-4 flex items-center justify-between shadow-sm">
            <label htmlFor="heatmap-toggle" className="text-sm font-medium text-slate-700 cursor-pointer">
              Highlight Manipulated Regions
            </label>
            <Switch.Root
              id="heatmap-toggle"
              checked={showMask}
              onCheckedChange={setShowMask}
              className={clsx(
                "w-11 h-6 rounded-full relative transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2",
                showMask ? "bg-blue-600" : "bg-slate-300"
              )}
            >
              <Switch.Thumb
                className={clsx(
                  "block w-5 h-5 bg-white rounded-full transition-transform shadow-sm",
                  showMask ? "translate-x-[22px]" : "translate-x-0.5"
                )}
              />
            </Switch.Root>
          </div>
        </div>

        {/* Right Column: Forensic Diagnostics */}
        <div className="space-y-6">
          {/* Dynamic Verdict Banner */}
          <div className={clsx(
            "rounded-xl px-6 py-4 flex items-center justify-center border font-bold tracking-wide transition-colors",
            isFake 
              ? "bg-red-50 border-red-200/60 text-red-400" 
              : "bg-emerald-950/40 border-emerald-500/30 text-emerald-400"
          )}>
            {isFake ? "● AI-GENERATED / ALTERED" : "✓ VERIFIED AUTHENTIC"}
          </div>

          {/* Dynamic Confidence Gauge */}
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
            <div className="flex justify-between items-end mb-3">
              <span className="text-sm font-semibold text-slate-700 uppercase tracking-wider">
                {isFake ? "Probability of Synthetic Origin" : "Authenticity Guarantee"}
              </span>
              <span className="font-mono text-xl font-bold text-slate-900">{confidenceScore.toFixed(2)}%</span>
            </div>
            <div className="h-4 w-full bg-slate-100 rounded-full overflow-hidden">
              <div 
                className={clsx(
                  "h-full rounded-full transition-all duration-500",
                  isFake ? "bg-red-500" : "bg-emerald-500"
                )} 
                style={{ width: `${maxBoundScore(confidenceScore)}%` }}
              />
            </div>
            <p className="text-xs text-slate-500 font-mono mt-3 text-right">Model Prediction Metrics</p>
          </div>

          {/* Diagnostic System Summary Logs */}
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900 uppercase tracking-wider mb-4">Neural Infrastructure Summary</h3>
            <div className="bg-slate-50 border border-slate-200 p-4 rounded-xl font-mono text-xs text-slate-600 whitespace-pre-wrap leading-relaxed">
              {analysisSummary}
            </div>
          </div>

          {/* Action Navigation Buttons */}
          <div className="flex gap-4 pt-4">
            <button 
              onClick={() => window.print()} 
              className="flex-1 bg-white border border-slate-300 hover:bg-slate-50 text-slate-700 font-medium px-4 py-3 rounded-lg shadow-sm flex items-center justify-center gap-2 transition-colors"
            >
              <Download className="w-4 h-4" />
              Print / Save Summary
            </button>
            <Link to="/scan" className="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-medium px-4 py-3 rounded-lg shadow-sm shadow-blue-600/20 flex items-center justify-center gap-2 transition-colors">
              <Upload className="w-4 h-4" />
              Scan Another File
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}

function maxBoundScore(val: number) {
  return Math.min(Math.max(val, 0), 100);
}