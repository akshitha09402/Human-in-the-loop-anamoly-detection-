import { useState } from "react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { Trash2, ChevronLeft, ChevronRight } from "lucide-react";
import PageContainer from "@/components/layout/PageContainer";
import PageHeader from "@/components/layout/PageHeader";
import { useWebSocket } from "@/contexts/WebSocketContext";
import { useFeedback } from "@/contexts/FeedbackContext";
import { sharedAnomalies } from "./Feedback";

const Historical = () => {
  const { historicalData, clearHistory } = useWebSocket();
  const { resetFeedback } = useFeedback();
  const [searchTerm, setSearchTerm] = useState("");
  const [serviceFilter, setServiceFilter] = useState("all");
  const [sortBy, setSortBy] = useState("timestamp");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20;

  // Get unique service types for filter
  const serviceTypes = Array.from(new Set(historicalData.map(item => item.service_type)));

  // Filter and sort data
  const filteredData = historicalData
    .filter(item => {
      const matchesSearch = 
        item.service_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
        item.protocol.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesService = serviceFilter === "all" || item.service_type === serviceFilter;
      return matchesSearch && matchesService;
    })
    .sort((a, b) => {
      if (sortBy === "timestamp") {
        return sortOrder === "asc" 
          ? new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
          : new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime();
      }
      if (sortBy === "risk_score") {
        return sortOrder === "asc" 
          ? a.risk_score - b.risk_score
          : b.risk_score - a.risk_score;
      }
      return 0;
    });

  // Calculate pagination
  const totalPages = Math.ceil(filteredData.length / itemsPerPage);
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const currentData = filteredData.slice(startIndex, endIndex);

  // Process data for charts
  const processChartData = () => {
    if (!filteredData.length) return [];

    // Group data by hour and calculate metrics
    const groupedData = filteredData.reduce((acc: any[], curr) => {
      const date = new Date(curr.timestamp);
      const hour = date.getHours();
      const hourKey = `${hour.toString().padStart(2, '0')}:00`;
      
      const existingHour = acc.find(item => item.hour === hourKey);

      if (existingHour) {
        existingHour.anomalyCount += curr.is_anomaly;
      } else {
        acc.push({
          hour: hourKey,
          anomalyCount: curr.is_anomaly,
        });
      }

      return acc;
    }, []);

    return groupedData
      .sort((a, b) => {
        const hourA = parseInt(a.hour.split(':')[0]);
        const hourB = parseInt(b.hour.split(':')[0]);
        return hourA - hourB;
      });
  };

  const chartData = processChartData();

  const handleSort = (column: string) => {
    if (sortBy === column) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortBy(column);
      setSortOrder("desc");
    }
  };

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
  };

  const handleClearHistory = () => {
    clearHistory();
    // Clear feedback loop entries from localStorage
    localStorage.removeItem('pendingAnomalies');
    // Reset feedback counters
    resetFeedback();
    // Clear shared anomalies array
    sharedAnomalies.length = 0;
    // Trigger storage event to notify Feedback component
    window.dispatchEvent(new Event('storage'));
  };

  return (
    <PageContainer>
      <PageHeader
        title="Historical Data"
        description="View and analyze historical network traffic predictions"
        action={
          <Button variant="destructive" onClick={handleClearHistory}>
            <Trash2 className="h-4 w-4 mr-2" />
            Clear History
          </Button>
        }
      />

      {/* Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <Input
          placeholder="Search by service or protocol..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
        <Select value={serviceFilter} onValueChange={setServiceFilter}>
          <SelectTrigger>
            <SelectValue placeholder="Filter by service type" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Services</SelectItem>
            {serviceTypes.map((service) => (
              <SelectItem key={service} value={service}>
                {service}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Charts and Table */}
      <Tabs defaultValue="anomalies" className="mb-8">
        <TabsList className="mb-4">
          <TabsTrigger value="anomalies">Anomaly Distribution</TabsTrigger>
          <TabsTrigger value="table">Detailed Records</TabsTrigger>
        </TabsList>
        
        <TabsContent value="anomalies">
          <Card>
            <CardHeader>
              <CardTitle>Anomaly Distribution</CardTitle>
              <CardDescription>
                Number of anomalies detected by hour
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-[400px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis 
                      dataKey="hour"
                      label={{ value: 'Hour', position: 'insideBottom', offset: -5 }}
                    />
                    <YAxis 
                      label={{ value: 'Number of Anomalies', angle: -90, position: 'insideLeft' }}
                    />
                    <Tooltip />
                    <Legend />
                    <Bar
                      dataKey="anomalyCount"
                      name="Anomalies"
                      fill="#ec4899"
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="table">
          <Card>
            <CardHeader>
              <CardTitle>Prediction History</CardTitle>
              <CardDescription>
                Detailed view of all predictions
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead 
                      className="cursor-pointer"
                      onClick={() => handleSort("timestamp")}
                    >
                      Timestamp {sortBy === "timestamp" && (sortOrder === "asc" ? "↑" : "↓")}
                    </TableHead>
                    <TableHead>Service Type</TableHead>
                    <TableHead>Protocol</TableHead>
                    <TableHead 
                      className="cursor-pointer"
                      onClick={() => handleSort("risk_score")}
                    >
                      Risk Score {sortBy === "risk_score" && (sortOrder === "asc" ? "↑" : "↓")}
                    </TableHead>
                    <TableHead>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {currentData.map((item, index) => (
                    <TableRow key={`${item.timestamp}-${index}`}>
                      <TableCell>{new Date(item.timestamp).toLocaleString()}</TableCell>
                      <TableCell>{item.service_type}</TableCell>
                      <TableCell>{item.protocol}</TableCell>
                      <TableCell>{item.risk_score.toFixed(3)}</TableCell>
                      <TableCell>
                        <span className={`font-medium ${item.is_anomaly ? 'text-red-500' : 'text-green-500'}`}>
                          {item.is_anomaly ? 'ANOMALY' : 'NORMAL'}
                        </span>
                      </TableCell>
                    </TableRow>
                  ))}
                  {currentData.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={5} className="text-center py-4">
                        No historical data available
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>

              {/* Pagination */}
              {totalPages > 1 && (
                <div className="flex items-center justify-between mt-4">
                  <div className="text-sm text-gray-500">
                    Showing {startIndex + 1} to {Math.min(endIndex, filteredData.length)} of {filteredData.length} entries
                  </div>
                  <div className="flex items-center space-x-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(currentPage - 1)}
                      disabled={currentPage === 1}
                    >
                      <ChevronLeft className="h-4 w-4" />
                    </Button>
                    {Array.from({ length: totalPages }, (_, i) => i + 1).map((page) => (
                      <Button
                        key={page}
                        variant={currentPage === page ? "default" : "outline"}
                        size="sm"
                        onClick={() => handlePageChange(page)}
                      >
                        {page}
                      </Button>
                    ))}
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handlePageChange(currentPage + 1)}
                      disabled={currentPage === totalPages}
                    >
                      <ChevronRight className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </PageContainer>
  );
};

export default Historical;
