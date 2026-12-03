import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import PageContainer from "@/components/layout/PageContainer";
import PageHeader from "@/components/layout/PageHeader";
import { Activity, Cpu, Shield } from "lucide-react";

const About = () => {
  return (
    <PageContainer>
      <PageHeader 
        title="About CellNetGuard" 
        description="Learn more about our AI-powered anomaly detection system"
      />
      
      <Card className="mb-8">
        <CardHeader>
          <CardTitle>Project Overview</CardTitle>
          <CardDescription>
            Understanding CellNetGuard's mission and capabilities
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-4">
            <h3 className="text-xl font-bold">Cellular Network Protection Reimagined</h3>
            <p className="text-slate-600 dark:text-slate-300">
              CellNetGuard is an advanced AI-powered anomaly detection system designed specifically for cellular networks. 
              By leveraging machine learning algorithms, CellNetGuard continuously monitors network traffic patterns to identify 
              potential security threats and unusual behaviors in cellular network data.
            </p>
          </div>
          
          <Separator />
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-lg">
              <div className="w-10 h-10 rounded-full bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-3">
                <Activity className="h-5 w-5 text-cell-indigo" />
              </div>
              <h4 className="text-lg font-semibold mb-2">Real-Time Monitoring</h4>
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                Continuous analysis of cellular network traffic with anomaly detection.
              </p>
            </div>
            
            <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-lg">
              <div className="w-10 h-10 rounded-full bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-3">
                <Cpu className="h-5 w-5 text-cell-indigo" />
              </div>
              <h4 className="text-lg font-semibold mb-2">AI-Powered Intelligence</h4>
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                Machine learning algorithms that identify patterns in network behavior.
              </p>
            </div>
            
            <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-lg">
              <div className="w-10 h-10 rounded-full bg-indigo-100 dark:bg-indigo-900/40 flex items-center justify-center mb-3">
                <Shield className="h-5 w-5 text-cell-indigo" />
              </div>
              <h4 className="text-lg font-semibold mb-2">Proactive Security</h4>
              <p className="text-slate-500 dark:text-slate-400 text-sm">
                Early detection of potential security issues in cellular networks.
              </p>
            </div>
          </div>
          
          <Separator />
          
          <div className="space-y-4">
            <h3 className="text-xl font-bold">How CellNetGuard Works</h3>
            <p className="text-slate-600 dark:text-slate-300">
              CellNetGuard uses a multi-layered approach to anomaly detection:
            </p>
            <ol className="list-decimal list-inside space-y-2 text-slate-600 dark:text-slate-300">
              <li>Collection of cellular network traffic data</li>
              <li>Processing and normalization of traffic patterns</li>
              <li>Application of machine learning models to identify deviations</li>
              <li>Analysis of detected anomalies</li>
              <li>Feedback loop to improve detection accuracy</li>
            </ol>
          </div>
        </CardContent>
      </Card>
    </PageContainer>
  );
};

export default About;
