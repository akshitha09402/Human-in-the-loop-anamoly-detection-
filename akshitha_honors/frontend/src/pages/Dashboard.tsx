import { useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import PageContainer from "@/components/layout/PageContainer";
import PageHeader from "@/components/layout/PageHeader";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { AlertTriangle, RefreshCw } from "lucide-react";
import { useWebSocket } from "@/contexts/WebSocketContext";

interface CaptureInterface {
  name: string;
  description: string;
}

interface CaptureStatus {
  mode: "demo" | "live";
  interface: string | null;
  error: string | null;
}

const getApiError = (payload: unknown, fallback: string) => {
  if (
    typeof payload === "object" &&
    payload !== null &&
    "detail" in payload &&
    typeof payload.detail === "string"
  ) {
    return payload.detail;
  }
  return fallback;
};

const parseCaptureStatus = (payload: unknown): CaptureStatus => {
  if (
    typeof payload !== "object" ||
    payload === null ||
    !("mode" in payload) ||
    (payload.mode !== "demo" && payload.mode !== "live") ||
    !("interface" in payload) ||
    !(typeof payload.interface === "string" || payload.interface === null) ||
    !("error" in payload) ||
    !(typeof payload.error === "string" || payload.error === null)
  ) {
    throw new Error("The capture service returned an invalid status.");
  }
  return {
    mode: payload.mode,
    interface: payload.interface,
    error: payload.error
  };
};

const parseCaptureInterfaces = (payload: unknown): CaptureInterface[] => {
  if (
    !Array.isArray(payload) ||
    !payload.every((item) =>
      typeof item === "object" &&
      item !== null &&
      "name" in item &&
      typeof item.name === "string" &&
      "description" in item &&
      typeof item.description === "string"
    )
  ) {
    throw new Error("The capture service returned an invalid interface list.");
  }
  return payload;
};

const Dashboard = () => {
  const [refreshing, setRefreshing] = useState(false);
  const [captureMode, setCaptureMode] = useState<"demo" | "live">("demo");
  const [captureInterfaces, setCaptureInterfaces] = useState<CaptureInterface[]>([]);
  const [selectedInterface, setSelectedInterface] = useState("");
  const [captureBusy, setCaptureBusy] = useState(false);
  const [captureError, setCaptureError] = useState<string | null>(null);
  const { dashboardData, reconnect } = useWebSocket();
  const {
    total_predictions,
    total_anomalies,
    current_prediction,
    graph_data
  } = dashboardData;

  useEffect(() => {
    let cancelled = false;

    const loadCaptureOptions = async () => {
      try {
        const [statusResponse, interfacesResponse] = await Promise.all([
          fetch("http://localhost:8000/api/capture/status"),
          fetch("http://localhost:8000/api/capture/interfaces")
        ]);
        const statusPayload: unknown = await statusResponse.json();
        const interfacesPayload: unknown = await interfacesResponse.json();

        if (!statusResponse.ok) {
          throw new Error(getApiError(statusPayload, "Unable to load capture status."));
        }
        if (!interfacesResponse.ok) {
          throw new Error(getApiError(interfacesPayload, "Unable to load capture interfaces."));
        }
        if (cancelled) return;

        const status = parseCaptureStatus(statusPayload);
        const interfaces = parseCaptureInterfaces(interfacesPayload);
        setCaptureMode(status.mode);
        setCaptureError(status.error);
        setCaptureInterfaces(interfaces);
        setSelectedInterface(status.interface || interfaces[0]?.name || "");
      } catch (error) {
        if (!cancelled) {
          setCaptureError(error instanceof Error ? error.message : "Unable to connect to the capture service.");
        }
      }
    };

    void loadCaptureOptions();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (captureMode !== "live") return;

    const intervalId = window.setInterval(async () => {
      try {
        const response = await fetch("http://localhost:8000/api/capture/status");
        const payload: unknown = await response.json();
        if (!response.ok) {
          throw new Error(getApiError(payload, "Unable to read capture status."));
        }
        const status = parseCaptureStatus(payload);
        setCaptureMode(status.mode);
        setCaptureError(status.error);
      } catch (error) {
        setCaptureError(error instanceof Error ? error.message : "Unable to read capture status.");
      }
    }, 1000);

    return () => window.clearInterval(intervalId);
  }, [captureMode]);

  const toggleLiveCapture = async () => {
    setCaptureBusy(true);
    setCaptureError(null);
    try {
      const starting = captureMode !== "live";
      const response = await fetch(`http://localhost:8000/api/capture/${starting ? "start" : "stop"}`, {
        method: "POST",
        headers: starting ? { "Content-Type": "application/json" } : undefined,
        body: starting ? JSON.stringify({ interface: selectedInterface }) : undefined
      });
      const payload: unknown = await response.json();
      if (!response.ok) {
        throw new Error(getApiError(payload, "Unable to change capture mode."));
      }
      const status = parseCaptureStatus(payload);
      setCaptureMode(status.mode);
      setCaptureError(status.error);
    } catch (error) {
      setCaptureError(error instanceof Error ? error.message : "Unable to change capture mode.");
    } finally {
      setCaptureBusy(false);
    }
  };

  // Handle refresh
  const handleRefresh = () => {
    setRefreshing(true);
    reconnect();
    setTimeout(() => setRefreshing(false), 1000);
  };

  // Health status indicators
  const networkHealth = { status: "good", uptime: "99.98%" };
  const securityStatus = { 
    status: current_prediction?.is_anomaly === 1 ? "warning" : "good", 
    alerts: total_anomalies
  };
  const apiStatus = { 
    status: "good", 
    count: total_predictions
  };

  return (
    <PageContainer>
      <PageHeader 
        title="Real-Time Dashboard" 
        description="Monitor network traffic and anomalies in real-time"
        action={
          <Button onClick={handleRefresh} disabled={refreshing}>
            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing..." : "Refresh Data"}
          </Button>
        }
      />
      
      <Card className="mb-8">
        <CardHeader>
          <CardTitle>Traffic Source</CardTitle>
          <CardDescription>
            Use saved demo data or capture authorized traffic through Npcap.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <select
              aria-label="Network interface"
              className="h-10 rounded-md border border-input bg-background px-3 text-sm"
              value={selectedInterface}
              onChange={(event) => setSelectedInterface(event.target.value)}
              disabled={captureMode === "live" || captureInterfaces.length === 0}
            >
              {captureInterfaces.length === 0 && <option value="">No capture interfaces available</option>}
              {captureInterfaces.map((networkInterface) => (
                <option key={networkInterface.name} value={networkInterface.name}>
                  {networkInterface.description}
                </option>
              ))}
            </select>
            <Button
              onClick={() => void toggleLiveCapture()}
              disabled={captureBusy || (captureMode !== "live" && !selectedInterface)}
              variant={captureMode === "live" ? "destructive" : "default"}
            >
              {captureBusy ? "Updating..." : captureMode === "live" ? "Stop Live Capture" : "Start Live Capture"}
            </Button>
            <span className="text-sm text-slate-500 dark:text-slate-400">
              Source: {captureMode === "live" ? `Live (${selectedInterface})` : "Demo dataset"}
            </span>
          </div>
          {captureError && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertTitle>Live capture unavailable</AlertTitle>
              <AlertDescription>{captureError}</AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>

      {/* System Health Status */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Network Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex justify-between items-center">
              <div className="flex items-center">
                <span className={`status-indicator status-${networkHealth.status} mr-2`}></span>
                <span className="font-medium">Healthy</span>
              </div>
              <div className="text-sm text-slate-500 dark:text-slate-400">
                Uptime: {networkHealth.uptime}
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Security Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex justify-between items-center">
              <div className="flex items-center">
                <span className={`status-indicator status-${securityStatus.status} mr-2`}></span>
                <span className="font-medium">{securityStatus.status === "warning" ? "Warning" : "Secure"}</span>
              </div>
              <div className="text-sm text-slate-500 dark:text-slate-400">
                Anomalies: {securityStatus.alerts}
              </div>
            </div>
          </CardContent>
        </Card>
        
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium">Data Points Checked</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex justify-between items-center">
              <div className="flex items-center">
                <span className={`status-indicator status-${apiStatus.status} mr-2`}></span>
                <span className="font-medium">Processing</span>
              </div>
              <div className="text-sm text-slate-500 dark:text-slate-400">
                Total: {apiStatus.count}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Latest Prediction */}
      <Card className="mb-8">
        <CardHeader>
          <CardTitle>Latest Prediction</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-gray-500">Service Type</p>
              <p className="font-medium">{current_prediction?.service_type || 'N/A'}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Protocol</p>
              <p className="font-medium">{current_prediction?.protocol || 'N/A'}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Risk Score</p>
              <p className="font-medium">{current_prediction?.risk_score?.toFixed(3) || 'N/A'}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Status</p>
              <p className={`font-medium ${current_prediction?.is_anomaly ? 'text-red-500' : 'text-green-500'}`}>
                {current_prediction?.is_anomaly ? 'ANOMALY' : 'NORMAL'}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Risk Score Graph */}
      <Card>
        <CardHeader>
          <CardTitle>Risk Score Trend</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={graph_data}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis
                  dataKey="timestamp"
                  tickFormatter={(value) => value.split(' ')[1]}
                />
                <YAxis />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="risk_score"
                  stroke="#2563eb"
                  strokeWidth={2}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </PageContainer>
  );
};

export default Dashboard;
