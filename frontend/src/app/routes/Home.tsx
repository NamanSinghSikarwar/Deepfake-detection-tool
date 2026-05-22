import { Link } from "react-router";
import { Search, FileSearch, Map as MapIcon, ArrowRight, Shield, Zap, Lock } from "lucide-react";
import { motion } from "motion/react";

export function Home() {
  return (
    <div className="flex flex-col items-center justify-center flex-1 w-full py-12">
      {/* Hero Section */}
      <div className="w-full text-center py-20">
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="max-w-4xl mx-auto space-y-8"
        >
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 border border-blue-100 text-blue-700 text-sm font-medium mb-4">
            <Zap className="w-4 h-4" />
            <span>New: Advanced Diffusion Model Detection</span>
          </div>
          <h1 className="text-5xl md:text-6xl font-extrabold text-slate-900 tracking-tight leading-tight">
            Verify Digital Authenticity <br className="hidden md:block" /> 
            <span className="text-transparent bg-clip-text bg-gradient-to-r from-blue-600 to-indigo-600">Instantly.</span>
          </h1>
          <p className="text-lg md:text-xl text-slate-600 max-w-2xl mx-auto leading-relaxed">
            Detect AI-generated imagery, deepfakes, and pixel manipulations with enterprise-grade machine learning models.
          </p>
          <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to="/scan"
              className="inline-flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white font-medium px-8 py-4 rounded-xl shadow-lg shadow-blue-600/20 transition-all hover:scale-105 active:scale-95 w-full sm:w-auto"
            >
              Upload Image to Scan
              <ArrowRight className="w-5 h-5" />
            </Link>
            <Link
              to="/history"
              className="inline-flex items-center justify-center gap-2 bg-white hover:bg-slate-50 text-slate-700 border border-slate-200 font-medium px-8 py-4 rounded-xl shadow-sm transition-all hover:scale-105 active:scale-95 w-full sm:w-auto"
            >
              View Dashboard
            </Link>
          </div>
        </motion.div>
      </div>

      {/* Trusted By Section */}
      <motion.div 
        initial={{ opacity: 0 }}
        whileInView={{ opacity: 1 }}
        viewport={{ once: true }}
        transition={{ delay: 0.3, duration: 0.8 }}
        className="w-full max-w-5xl border-y border-slate-200/50 py-10 my-16 bg-white/30 backdrop-blur-sm rounded-3xl"
      >
        <p className="text-center text-sm font-semibold text-slate-400 uppercase tracking-wider mb-6">Trusted by security teams at</p>
        <div className="flex flex-wrap justify-center gap-12 opacity-60 grayscale">
          {/* Mock company logos */}
          <div className="text-xl font-bold font-mono tracking-tight flex items-center gap-1"><Shield className="w-5 h-5"/> SecureNet</div>
          <div className="text-xl font-bold font-sans tracking-tight">FinCorp</div>
          <div className="text-xl font-bold font-serif tracking-tight">Global Media</div>
          <div className="text-xl font-bold font-sans tracking-tighter">TECH.IO</div>
          <div className="text-xl font-bold font-mono tracking-tight flex items-center gap-1"><Lock className="w-5 h-5"/> Vault Systems</div>
        </div>
      </motion.div>

      {/* Features Grid */}
      <div className="w-full max-w-6xl mt-12 mb-24">
        <div className="text-center mb-16">
          <h2 className="text-3xl font-bold text-slate-900">Enterprise-Grade Forensic Tools</h2>
          <p className="text-slate-500 mt-4 max-w-2xl mx-auto">Our multi-layered approach ensures no manipulation goes undetected.</p>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 text-left">
          <FeatureCard
            icon={<Search className="w-6 h-6 text-blue-600" strokeWidth={1.5} />}
            title="Pixel-Level Detection"
            description="Analyzes noise patterns and artifacts typical of GANs and diffusion models at a microscopic level."
            delay={0.1}
          />
          <FeatureCard
            icon={<FileSearch className="w-6 h-6 text-indigo-600" strokeWidth={1.5} />}
            title="Metadata Auditing"
            description="Inspects file headers, missing EXIF data, and structural anomalies stripped by generation tools."
            delay={0.2}
          />
          <FeatureCard
            icon={<MapIcon className="w-6 h-6 text-emerald-600" strokeWidth={1.5} />}
            title="Tamper Mapping"
            description="Generates heatmaps to visually isolate regions that have been cloned, spliced, or synthetically altered."
            delay={0.3}
          />
        </div>
      </div>

      {/* How it Works */}
      <div className="w-full max-w-6xl py-24 border-t border-slate-200/50">
        <div className="text-center mb-16">
          <h2 className="text-3xl font-bold text-slate-900">How It Works</h2>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-12 relative">
          {/* Connecting Line */}
          <div className="hidden md:block absolute top-8 left-[15%] right-[15%] h-0.5 bg-gradient-to-r from-blue-100 via-indigo-200 to-emerald-100 z-0" />
          
          <StepCard 
            number="01"
            title="Upload Media"
            description="Drop your image or document into our secure sandbox environment."
            delay={0.1}
          />
          <StepCard 
            number="02"
            title="AI Analysis"
            description="Our neural networks process the file against millions of known manipulation signatures."
            delay={0.3}
          />
          <StepCard 
            number="03"
            title="Get Report"
            description="Receive a detailed forensic breakdown with visual heatmaps and metadata logs."
            delay={0.5}
          />
        </div>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, description, delay }: { icon: React.ReactNode; title: string; description: string; delay: number }) {
  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true }}
      transition={{ delay, duration: 0.5 }}
      className="bg-white/80 backdrop-blur-sm border border-slate-200 rounded-2xl p-8 shadow-[0_4px_20px_rgba(0,0,0,0.03)] flex flex-col items-start gap-5 hover:shadow-[0_8px_30px_rgba(37,99,235,0.08)] transition-all duration-300"
    >
      <div className="w-14 h-14 rounded-xl bg-slate-50 flex items-center justify-center border border-slate-100 shadow-inner">
        {icon}
      </div>
      <div>
        <h3 className="text-xl font-bold text-slate-900 mb-3">{title}</h3>
        <p className="text-slate-500 leading-relaxed">{description}</p>
      </div>
    </motion.div>
  );
}

function StepCard({ number, title, description, delay }: { number: string; title: string; description: string; delay: number }) {
  return (
    <motion.div 
      initial={{ opacity: 0, scale: 0.95 }}
      whileInView={{ opacity: 1, scale: 1 }}
      viewport={{ once: true }}
      transition={{ delay, duration: 0.5 }}
      className="relative z-10 flex flex-col items-center text-center"
    >
      <div className="w-16 h-16 rounded-full bg-white border-4 border-slate-50 shadow-lg shadow-blue-900/5 flex items-center justify-center mb-6">
        <span className="text-lg font-bold font-mono text-blue-600">{number}</span>
      </div>
      <h3 className="text-xl font-bold text-slate-900 mb-3">{title}</h3>
      <p className="text-slate-500 leading-relaxed max-w-sm">{description}</p>
    </motion.div>
  );
}