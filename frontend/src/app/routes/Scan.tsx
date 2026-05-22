import { useState, useEffect, useRef } from "react";
import { UploadCloud } from "lucide-react";
import { useNavigate } from "react-router";
import { motion, AnimatePresence } from "motion/react";

export function Scan() {
  const [scanState, setScanState] = useState<"idle" | "scanning">("idle");
  const [progress, setProgress] = useState(0);
  const [stepText, setStepText] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  
  const fileInputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  // Handle local system file selections
  const handleFileChange = (file: File) => {
    if (file.size > 10 * 1024 * 1024) {
      alert("File size exceeds 10MB limit.");
      return;
    }
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    
    // Automatically kick-off scanning state transition once file registers
    setScanState("scanning");
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  useEffect(() => {
    if (scanState === "scanning" && selectedFile) {
      const steps = [
        "[1/3] Decompressing matrix...",
        "[2/3] Analyzing noise pattern...",
        "[3/3] Cross-referencing EXIF data...",
        "Finalizing forensic report..."
      ];
      
      let currentProgress = 0;
      let networkResponseData: any = null;
      let isNetworkComplete = false;

      // 1. Kick-off the real backend API upload asynchronously
      const formData = new FormData();
      formData.append("image", selectedFile); 

      fetch("http://127.0.0.1:5000/api/detect", {
        method: "POST",
        body: formData,
      })
        .then((res) => {
          if (!res.ok) throw new Error("Server rejected image check processing.");
          return res.json();
        })
        .then((data) => {
          networkResponseData = data;
          isNetworkComplete = true;
        })
        .catch((err) => {
          console.error(err);
          alert("Flask connection failure. Is your backend running on port 5000?");
          setScanState("idle");
          setProgress(0);
        });

      // 2. Control visual UI ticks based on progress state metrics
      const interval = setInterval(() => {
        currentProgress += 1;
        
        // Hold progress at 95% if the ML model is still thinking on your machine
        if (currentProgress >= 95 && !isNetworkComplete) {
          currentProgress = 95;
        }

        setProgress(currentProgress);
        
        if (currentProgress < 33) setStepText(steps[0]);
        else if (currentProgress < 66) setStepText(steps[1]);
        else if (currentProgress < 95) setStepText(steps[2]);
        else setStepText(steps[3]);

        // Break loop and route forward only when progress reaches 100% AND backend returns data
        if (currentProgress >= 100 && networkResponseData) {
          clearInterval(interval);
          setTimeout(() => {
            // Forward real ML payload data seamlessly into your layout view route
            navigate("/report", { state: { result: networkResponseData, previewUrl: previewUrl } });
          }, 400);
        }
      }, 35);

      return () => {
        clearInterval(interval);
        if (previewUrl) URL.revokeObjectURL(previewUrl); // Cleanup memory
      };
    }
  }, [scanState, selectedFile, navigate]);

  return (
    <div className="flex-1 flex flex-col items-center justify-center py-10 max-w-2xl mx-auto w-full">
      <div className="w-full text-center mb-8">
        <h2 className="text-2xl font-bold text-slate-900 mb-2">Upload Image</h2>
        <p className="text-slate-500">Submit a photo to run verification checks.</p>
      </div>

      {/* Hidden native input element */}
      <input 
        type="file"
        ref={fileInputRef}
        className="hidden"
        accept="image/png, image/jpeg, image/jpg, image/webp"
        onChange={(e) => e.target.files?.[0] && handleFileChange(e.target.files[0])}
      />

      <div className="w-full relative h-[400px]">
        <AnimatePresence mode="wait">
          {scanState === "idle" ? (
            <motion.div
              key="idle"
              initial={{ opacity: 0, scale: 0.98 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.98 }}
              className="absolute inset-0 bg-sky-50 border-2 border-dashed border-blue-300 rounded-2xl flex flex-col items-center justify-center p-8 cursor-pointer hover:bg-sky-100 transition-colors"
              onClick={() => fileInputRef.current?.click()}
              onDragOver={handleDragOver}
              onDrop={handleDrop}
            >
              <div className="w-16 h-16 bg-white rounded-full flex items-center justify-center shadow-sm mb-4">
                <UploadCloud className="w-8 h-8 text-blue-500" />
              </div>
              <h3 className="text-lg font-medium text-slate-900 mb-1">
                Drag and drop your image file here
              </h3>
              <p className="text-slate-500 text-sm mb-6">or click to browse local files</p>
              <p className="text-xs text-slate-400 font-mono">Accepts PNG, JPG, WEBP up to 10MB.</p>
            </motion.div>
          ) : (
            <motion.div
              key="scanning"
              initial={{ opacity: 0, scale: 0.98 }}
              animate={{ opacity: 1, scale: 1 }}
              className="absolute inset-0 bg-white border border-slate-200 shadow-sm rounded-2xl overflow-hidden flex flex-col"
            >
              <div className="relative flex-1 bg-slate-900 overflow-hidden flex items-center justify-center">
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt="Scanning target"
                    className="max-w-full max-h-full object-contain"
                  />
                )}
                
                {/* Laser Scanning Bar */}
                <motion.div
                  className="absolute top-0 left-0 right-0 h-24 bg-gradient-to-b from-transparent to-blue-500/30 border-b-2 border-blue-500"
                  initial={{ top: "-10%" }}
                  animate={{ top: "110%" }}
                  transition={{
                    duration: 1.8,
                    repeat: Infinity,
                    ease: "linear",
                  }}
                />
              </div>

              <div className="p-6 bg-white border-t border-slate-200">
                <div className="flex justify-between items-center mb-2 font-mono text-sm">
                  <span className="text-slate-700">{stepText}</span>
                  <span className="text-blue-600 font-semibold">{progress}%</span>
                </div>
                <div className="h-2 w-full bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-blue-600 transition-all duration-75 ease-linear"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}