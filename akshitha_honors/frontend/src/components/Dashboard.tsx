import React from 'react';
import useWebSocket from '../hooks/useWebSocket';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "./ui/card";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

const Dashboard: React.FC = () => {
  const dashboardData = useWebSocket();
  const {
    total_predictions,
    total_anomalies,
    current_prediction,
    graph_data
  } = dashboardData;

  return (
    <div className="p-6 space-y-6">
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Total Predictions</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold">{total_predictions}</div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Security Status</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-red-500">{total_anomalies}</div>
            <div className="text-sm text-gray-500">Anomalies Detected</div>
          </CardContent>
        </Card>
      </div>

      {/* Latest Prediction */}
      <Card>
        <CardHeader>
          <CardTitle>Latest Prediction</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-sm text-gray-500">Service Type</p>
              <p className="font-medium">{current_prediction.service_type}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Protocol</p>
              <p className="font-medium">{current_prediction.protocol}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Risk Score</p>
              <p className="font-medium">{current_prediction.risk_score.toFixed(3)}</p>
            </div>
            <div>
              <p className="text-sm text-gray-500">Status</p>
              <p className={`font-medium ${current_prediction.is_anomaly ? 'text-red-500' : 'text-green-500'}`}>
                {current_prediction.is_anomaly ? 'ANOMALY' : 'NORMAL'}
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
    </div>
  );
};

export default Dashboard; 