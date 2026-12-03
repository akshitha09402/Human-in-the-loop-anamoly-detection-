import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Activity, ArrowRight } from "lucide-react";

const Index = () => {
  return (
    <div className="min-h-[calc(100vh-4rem)] flex flex-col">
      {/* Hero section */}
      <div className="flex-1 relative overflow-hidden tech-pattern bg-slate-50 dark:bg-slate-900">
        <div className="absolute inset-0 bg-gradient-to-r from-white/90 to-white/80 dark:from-slate-900/90 dark:to-slate-900/80"></div>
        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col items-center justify-center h-full py-16 text-center">
          <div className="w-20 h-20 rounded-full bg-cell-indigo flex items-center justify-center mb-8 animate-pulse-slow">
            <Activity className="h-10 w-10 text-white" />
          </div>
          
          <h1 className="text-5xl md:text-6xl font-bold text-slate-900 dark:text-white mb-6">
            <span className="text-cell-indigo">Cell</span>
            <span>Net</span>
            <span className="text-cell-indigo">Guard</span>
          </h1>
          
          <p className="text-xl md:text-2xl text-slate-600 dark:text-slate-300 mb-8 max-w-3xl">
            AI-Powered Anomaly Detection for Cellular Networks
          </p>
          
          <p className="text-slate-500 dark:text-slate-400 mb-10 max-w-2xl">
            Harness the power of artificial intelligence to detect, analyze, and prevent anomalies in cellular network traffic with unparalleled accuracy and speed.
          </p>
          
          <div className="flex flex-col sm:flex-row gap-4 w-full max-w-md justify-center">
            <Button asChild size="lg" className="gap-2 text-lg">
              <Link to="/dashboard">
                Start Monitoring
                <ArrowRight className="h-5 w-5" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg" className="gap-2 text-lg">
              <Link to="/about">
                Learn More
              </Link>
            </Button>
          </div>
        </div>
      </div>

      {/* Features section */}
      <div className="bg-white dark:bg-slate-800 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-slate-900 dark:text-white mb-2">Key Features</h2>
            <p className="text-slate-500 dark:text-slate-400">Powerful tools to protect your network</p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {/* Feature 1 */}
            <div className="bg-slate-50 dark:bg-slate-900 p-6 rounded-lg border border-slate-200 dark:border-slate-700 transition-transform hover:scale-105">
              <div className="w-12 h-12 rounded-lg bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-4">
                <Activity className="h-6 w-6 text-cell-indigo" />
              </div>
              <h3 className="text-xl font-semibold text-slate-900 dark:text-white mb-2">Real-Time Monitoring</h3>
              <p className="text-slate-500 dark:text-slate-400">Monitor network traffic in real-time with advanced visualization and anomaly detection.</p>
            </div>
            
            {/* Feature 2 */}
            <div className="bg-slate-50 dark:bg-slate-900 p-6 rounded-lg border border-slate-200 dark:border-slate-700 transition-transform hover:scale-105">
              <div className="w-12 h-12 rounded-lg bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-4">
                <svg className="h-6 w-6 text-cell-indigo" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                </svg>
              </div>
              <h3 className="text-xl font-semibold text-slate-900 dark:text-white mb-2">Historical Analysis</h3>
              <p className="text-slate-500 dark:text-slate-400">Analyze past network behavior to identify patterns and trends in cellular network traffic.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Index;
