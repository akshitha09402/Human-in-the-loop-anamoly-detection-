import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Info } from "lucide-react";
import PageContainer from "@/components/layout/PageContainer";
import PageHeader from "@/components/layout/PageHeader";
import { useFeedback } from "@/contexts/FeedbackContext";
import { useWebSocket } from "@/contexts/WebSocketContext";

interface StoredAnomaly {
  id: number;
  timestamp: string;
  service_type: string;
  protocol: string;
  risk_score: number;
  traffic_score: number;
  resource_score: number;
  connection_score: number;
  is_anomaly: number;
  human_validated: number;
}

// Create a shared state for anomalies that persists in localStorage
const getStoredAnomalies = (): StoredAnomaly[] => {
  const stored = localStorage.getItem('pendingAnomalies');
  return stored ? JSON.parse(stored) : [];
};

const storeAnomalies = (anomalies: StoredAnomaly[]) => {
  localStorage.setItem('pendingAnomalies', JSON.stringify(anomalies));
};

// Make sharedAnomalies accessible globally
export let sharedAnomalies: StoredAnomaly[] = getStoredAnomalies();

const Feedback = () => {
  const [currentAnomalies, setCurrentAnomalies] = useState<StoredAnomaly[]>(sharedAnomalies);
  const { falsePositives, truePositives, incrementFalsePositives, incrementTruePositives, resetFeedback } = useFeedback();
  const { dashboardData } = useWebSocket();

  // Listen for storage changes to handle clearing of history
  useEffect(() => {
    const handleStorageChange = () => {
      const stored = localStorage.getItem('pendingAnomalies');
      if (!stored) {
        // If pendingAnomalies is removed, clear the current anomalies
        sharedAnomalies = [];
        setCurrentAnomalies([]);
        // Reset feedback counters
        resetFeedback();
      }
    };

    window.addEventListener('storage', handleStorageChange);
    return () => window.removeEventListener('storage', handleStorageChange);
  }, [resetFeedback]);

  // Update current anomalies when new prediction arrives
  useEffect(() => {
    if (dashboardData?.current_prediction && dashboardData.current_prediction.is_anomaly === 1) {
      // Create a new anomaly entry
      const newAnomaly: StoredAnomaly = {
        id: Date.now(), // Temporary ID
        timestamp: dashboardData.current_prediction.timestamp,
        service_type: dashboardData.current_prediction.service_type,
        protocol: dashboardData.current_prediction.protocol,
        risk_score: dashboardData.current_prediction.risk_score,
        traffic_score: dashboardData.current_prediction.traffic_score,
        resource_score: dashboardData.current_prediction.resource_score,
        connection_score: dashboardData.current_prediction.connection_score,
        is_anomaly: 1,
        human_validated: 0
      };

      // Check if this anomaly is already in the list
      const isDuplicate = sharedAnomalies.some(
        a => a.timestamp === newAnomaly.timestamp && 
             a.service_type === newAnomaly.service_type &&
             a.protocol === newAnomaly.protocol
      );

      if (!isDuplicate) {
        // Update shared state
        sharedAnomalies = [...sharedAnomalies, newAnomaly];
        // Store in localStorage
        storeAnomalies(sharedAnomalies);
        // Update local state
        setCurrentAnomalies(sharedAnomalies);
      }
    }
  }, [dashboardData?.current_prediction]);

  const handleValidation = (id: number, isValid: boolean) => {
    // Update the appropriate counter
    if (isValid) {
      incrementTruePositives();
    } else {
      incrementFalsePositives();
    }
    
    // Remove the validated anomaly from shared state
    sharedAnomalies = sharedAnomalies.filter(a => a.id !== id);
    // Update localStorage
    storeAnomalies(sharedAnomalies);
    // Update local state
    setCurrentAnomalies(sharedAnomalies);
  };

  // Filter out validated anomalies and keep only recent ones (last 5 minutes)
  const pendingAnomalies = currentAnomalies
    .filter(data => data.human_validated === 0)
    .filter(data => new Date(data.timestamp).getTime() > Date.now() - 5 * 60 * 1000);

  return (
    <PageContainer>
      <PageHeader
        title="Feedback Loop"
        description="Review and validate current anomalies"
      />

      <Alert className="mb-6">
        <Info className="h-4 w-4" />
        <AlertDescription>
          Unvalidated anomalies will persist even after refreshing the page to ensure no security incidents are missed.
          The counters below will be reset when you click the "Refresh Data" button in the Dashboard.
        </AlertDescription>
      </Alert>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <Card>
          <CardHeader>
            <div className="flex justify-between items-center">
              <CardTitle className="text-lg">True Positives</CardTitle>
              <Badge variant="default" className="text-lg px-3 py-1">
                {truePositives}
              </Badge>
            </div>
            <CardDescription>
              Confirmed anomalies that were correctly identified
            </CardDescription>
          </CardHeader>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex justify-between items-center">
              <CardTitle className="text-lg">False Positives</CardTitle>
              <Badge variant="destructive" className="text-lg px-3 py-1">
                {falsePositives}
              </Badge>
            </div>
            <CardDescription>
              Anomalies that were incorrectly identified
            </CardDescription>
          </CardHeader>
        </Card>
      </div>

      <div className="space-y-6">
        <h2 className="text-xl font-semibold">Pending Anomalies</h2>
        {pendingAnomalies.length === 0 ? (
          <Card>
            <CardContent className="pt-6">
              <p className="text-center text-slate-500">
                {dashboardData?.current_prediction?.is_anomaly === 1 
                  ? "Processing new anomaly..." 
                  : "No current anomalies to validate"}
              </p>
            </CardContent>
          </Card>
        ) : (
          pendingAnomalies.map((anomaly) => (
            <Card key={anomaly.id}>
              <CardHeader>
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-lg">
                      Anomaly in {anomaly.service_type} Traffic
                    </CardTitle>
                    <CardDescription>
                      Detected at{" "}
                      {new Date(anomaly.timestamp).toLocaleString()}
                    </CardDescription>
                  </div>
                  <Badge variant="destructive">Pending Review</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div>
                    <h4 className="font-medium mb-2">Details:</h4>
                    <ul className="list-disc list-inside space-y-1 text-slate-600">
                      <li>Service Type: {anomaly.service_type}</li>
                      <li>Protocol: {anomaly.protocol}</li>
                      <li>Risk Score: {anomaly.risk_score.toFixed(4)}</li>
                      <li>Traffic Score: {anomaly.traffic_score.toFixed(4)}</li>
                      <li>Resource Score: {anomaly.resource_score.toFixed(4)}</li>
                      <li>Connection Score: {anomaly.connection_score.toFixed(4)}</li>
                      <li>Time: {new Date(anomaly.timestamp).toLocaleTimeString()}</li>
                    </ul>
                  </div>
                  <div className="flex space-x-4">
                    <Button
                      variant="destructive"
                      onClick={() => handleValidation(anomaly.id, false)}
                    >
                      Mark as False Positive
                    </Button>
                    <Button
                      variant="default"
                      onClick={() => handleValidation(anomaly.id, true)}
                    >
                      Confirm Anomaly
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </PageContainer>
  );
};

export default Feedback;
