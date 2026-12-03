
import { useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { useToast } from "@/hooks/use-toast";
import PageContainer from "@/components/layout/PageContainer";
import PageHeader from "@/components/layout/PageHeader";
import { Eye, EyeOff, Lock, Save, Trash2, User } from "lucide-react";

type RuleType = "blacklist" | "whitelist";

interface IPRules {
  blacklist: string[];
  whitelist: string[];
}

const IP_RULES_URL = "http://localhost:8000/api/ip-rules";

const isStringArray = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === "string");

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

const parseIPRules = (payload: unknown): IPRules => {
  if (
    typeof payload !== "object" ||
    payload === null ||
    !("blacklist" in payload) ||
    !isStringArray(payload.blacklist) ||
    !("whitelist" in payload) ||
    !isStringArray(payload.whitelist)
  ) {
    throw new Error("The capture service returned an invalid IP rule list.");
  }
  return { blacklist: payload.blacklist, whitelist: payload.whitelist };
};

const Settings = () => {
  const [apiKey, setApiKey] = useState("sk_live_51HU37UXXXXX");
  const [showApiKey, setShowApiKey] = useState(false);
  const [formState, setFormState] = useState({
    firstName: "Jane",
    lastName: "Doe",
    email: "jane.doe@example.com",
    company: "Acme Corp",
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
    notifications: {
      email: true,
      browser: true,
      sms: false,
      criticalOnly: false
    },
    preferences: {
      darkMode: true,
      compactView: false,
      autoRefresh: true,
      refreshInterval: 5
    }
  });
  const { toast } = useToast();
  const [ipRules, setIpRules] = useState<IPRules>({ blacklist: [], whitelist: [] });
  const [ruleInputs, setRuleInputs] = useState<Record<RuleType, string>>({ blacklist: "", whitelist: "" });
  const [rulesLoading, setRulesLoading] = useState(true);
  const [rulesBusy, setRulesBusy] = useState(false);
  const [rulesError, setRulesError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const loadRules = async () => {
      try {
        const response = await fetch(IP_RULES_URL);
        const payload: unknown = await response.json();
        if (!response.ok) {
          throw new Error(getApiError(payload, "Unable to load IP rules."));
        }
        if (!cancelled) setIpRules(parseIPRules(payload));
      } catch (error) {
        if (!cancelled) {
          setRulesError(error instanceof Error ? error.message : "Unable to load IP rules.");
        }
      } finally {
        if (!cancelled) setRulesLoading(false);
      }
    };
    void loadRules();
    return () => {
      cancelled = true;
    };
  }, []);

  const updateFormState = (field: string, value: any) => {
    setFormState(prev => ({
      ...prev,
      [field]: value
    }));
  };

  const updateNestedFormState = (category: 'notifications' | 'preferences', field: string, value: any) => {
    setFormState(prev => ({
      ...prev,
      [category]: {
        ...prev[category],
        [field]: value
      }
    }));
  };

  const handleProfileSave = () => {
    toast({
      title: "Profile updated",
      description: "Your profile has been updated successfully.",
      duration: 3000,
    });
  };

  const handlePasswordSave = () => {
    if (formState.newPassword !== formState.confirmPassword) {
      toast({
        title: "Passwords do not match",
        description: "Please make sure your new password and confirm password match.",
        variant: "destructive",
        duration: 3000,
      });
      return;
    }

    toast({
      title: "Password updated",
      description: "Your password has been updated successfully.",
      duration: 3000,
    });

    setFormState(prev => ({
      ...prev,
      currentPassword: "",
      newPassword: "",
      confirmPassword: ""
    }));
  };

  const resetApiKey = () => {
    const newKey = "sk_live_" + Math.random().toString(36).substring(2, 15);
    setApiKey(newKey);
    
    toast({
      title: "API Key Reset",
      description: "Your API key has been reset. Make sure to update your applications.",
      duration: 5000,
    });
  };

  const updateRuleInput = (ruleType: RuleType, value: string) => {
    setRuleInputs((previous) => ({ ...previous, [ruleType]: value }));
  };

  const addIpRule = async (ruleType: RuleType) => {
    const ipAddress = ruleInputs[ruleType].trim();
    if (!ipAddress) return;

    setRulesBusy(true);
    setRulesError(null);
    try {
      const response = await fetch(IP_RULES_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rule_type: ruleType, ip_address: ipAddress })
      });
      const payload: unknown = await response.json();
      if (!response.ok) {
        throw new Error(getApiError(payload, "Unable to add IP rule."));
      }
      setIpRules(parseIPRules(payload));
      updateRuleInput(ruleType, "");
      toast({ title: "IP rule added", description: `${ipAddress} was added to the ${ruleType}.` });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unable to add IP rule.";
      setRulesError(message);
      toast({ title: "Could not add IP rule", description: message, variant: "destructive" });
    } finally {
      setRulesBusy(false);
    }
  };

  const removeIpRule = async (ruleType: RuleType, ipAddress: string) => {
    setRulesBusy(true);
    setRulesError(null);
    try {
      const response = await fetch(IP_RULES_URL, {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ rule_type: ruleType, ip_address: ipAddress })
      });
      const payload: unknown = await response.json();
      if (!response.ok) {
        throw new Error(getApiError(payload, "Unable to remove IP rule."));
      }
      setIpRules(parseIPRules(payload));
      toast({ title: "IP rule removed", description: `${ipAddress} was removed from the ${ruleType}.` });
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unable to remove IP rule.";
      setRulesError(message);
      toast({ title: "Could not remove IP rule", description: message, variant: "destructive" });
    } finally {
      setRulesBusy(false);
    }
  };

  const renderIPRuleList = (ruleType: RuleType, title: string, description: string) => (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex flex-col gap-2 sm:flex-row">
          <Input
            aria-label={`${title} IP address`}
            placeholder="IPv4 or IPv6 address"
            value={ruleInputs[ruleType]}
            onChange={(event) => updateRuleInput(ruleType, event.target.value)}
            disabled={rulesBusy}
          />
          <Button onClick={() => void addIpRule(ruleType)} disabled={rulesBusy || !ruleInputs[ruleType].trim()}>
            Add IP
          </Button>
        </div>
        {rulesLoading ? (
          <p className="text-sm text-slate-500">Loading saved rules...</p>
        ) : ipRules[ruleType].length === 0 ? (
          <p className="text-sm text-slate-500">No IP addresses in this list.</p>
        ) : (
          <ul className="divide-y rounded-md border">
            {ipRules[ruleType].map((ipAddress) => (
              <li key={ipAddress} className="flex items-center justify-between gap-3 px-3 py-2">
                <span className="font-mono text-sm">{ipAddress}</span>
                <Button
                  variant="ghost"
                  size="sm"
                  aria-label={`Remove ${ipAddress} from ${ruleType}`}
                  onClick={() => void removeIpRule(ruleType, ipAddress)}
                  disabled={rulesBusy}
                >
                  <Trash2 className="mr-2 h-4 w-4" />
                  Remove
                </Button>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );

  return (
    <PageContainer>
      <PageHeader 
        title="Settings" 
        description="Manage your account settings and preferences"
      />
      
      <Tabs defaultValue="profile" className="mb-8">
        <TabsList className="mb-4">
          <TabsTrigger value="profile">Profile</TabsTrigger>
          <TabsTrigger value="security">Security</TabsTrigger>
          <TabsTrigger value="notifications">Notifications</TabsTrigger>
          <TabsTrigger value="preferences">Preferences</TabsTrigger>
          <TabsTrigger value="network-rules">IP Rules</TabsTrigger>
        </TabsList>
        
        {/* Profile Tab */}
        <TabsContent value="profile">
          <Card>
            <CardHeader>
              <CardTitle>Profile Information</CardTitle>
              <CardDescription>
                Manage your personal information and company details
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center space-x-4">
                <div className="w-16 h-16 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center">
                  <User className="h-8 w-8 text-slate-500 dark:text-slate-400" />
                </div>
                <div>
                  <h3 className="text-lg font-medium">{formState.firstName} {formState.lastName}</h3>
                  <p className="text-sm text-slate-500 dark:text-slate-400">{formState.email}</p>
                </div>
              </div>
              
              <Separator />
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="firstName">First Name</Label>
                  <Input 
                    id="firstName" 
                    value={formState.firstName} 
                    onChange={(e) => updateFormState('firstName', e.target.value)} 
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="lastName">Last Name</Label>
                  <Input 
                    id="lastName" 
                    value={formState.lastName} 
                    onChange={(e) => updateFormState('lastName', e.target.value)} 
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="email">Email</Label>
                  <Input 
                    id="email" 
                    type="email" 
                    value={formState.email} 
                    onChange={(e) => updateFormState('email', e.target.value)} 
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="company">Company</Label>
                  <Input 
                    id="company" 
                    value={formState.company} 
                    onChange={(e) => updateFormState('company', e.target.value)} 
                  />
                </div>
              </div>
            </CardContent>
            <CardFooter className="flex justify-end">
              <Button onClick={handleProfileSave}>
                <Save className="h-4 w-4 mr-2" />
                Save Changes
              </Button>
            </CardFooter>
          </Card>
        </TabsContent>
        
        {/* Security Tab */}
        <TabsContent value="security">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Password Card */}
            <Card>
              <CardHeader>
                <CardTitle>Change Password</CardTitle>
                <CardDescription>
                  Update your password to maintain account security
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="currentPassword">Current Password</Label>
                  <Input 
                    id="currentPassword" 
                    type="password" 
                    value={formState.currentPassword} 
                    onChange={(e) => updateFormState('currentPassword', e.target.value)} 
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="newPassword">New Password</Label>
                  <Input 
                    id="newPassword" 
                    type="password" 
                    value={formState.newPassword} 
                    onChange={(e) => updateFormState('newPassword', e.target.value)} 
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="confirmPassword">Confirm New Password</Label>
                  <Input 
                    id="confirmPassword" 
                    type="password" 
                    value={formState.confirmPassword} 
                    onChange={(e) => updateFormState('confirmPassword', e.target.value)} 
                  />
                </div>
              </CardContent>
              <CardFooter>
                <Button 
                  className="ml-auto" 
                  onClick={handlePasswordSave}
                  disabled={!formState.currentPassword || !formState.newPassword || !formState.confirmPassword}
                >
                  <Lock className="h-4 w-4 mr-2" />
                  Update Password
                </Button>
              </CardFooter>
            </Card>
            
            {/* API Key Card */}
            <Card>
              <CardHeader>
                <CardTitle>API Key Management</CardTitle>
                <CardDescription>
                  Manage your API keys for integrating with CellNetGuard
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="apiKey">API Key</Label>
                  <div className="flex">
                    <Input 
                      id="apiKey" 
                      type={showApiKey ? "text" : "password"} 
                      value={apiKey} 
                      readOnly 
                      className="rounded-r-none"
                    />
                    <Button 
                      variant="outline"
                      size="icon" 
                      onClick={() => setShowApiKey(!showApiKey)}
                      className="rounded-l-none border-l-0"
                    >
                      {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </Button>
                  </div>
                </div>
                <div className="text-sm text-slate-500 dark:text-slate-400">
                  <p>This API key has full access to your account. Keep it secure and do not share it.</p>
                </div>
              </CardContent>
              <CardFooter>
                <Button 
                  variant="outline" 
                  className="ml-auto"
                  onClick={resetApiKey}
                >
                  Reset API Key
                </Button>
              </CardFooter>
            </Card>
          </div>
        </TabsContent>
        
        {/* Notifications Tab */}
        <TabsContent value="notifications">
          <Card>
            <CardHeader>
              <CardTitle>Notification Settings</CardTitle>
              <CardDescription>
                Customize how you receive alerts and notifications
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h3 className="text-base font-medium">Notification Channels</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-y-4">
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="email-notifications"
                      checked={formState.notifications.email}
                      onCheckedChange={(checked) => updateNestedFormState('notifications', 'email', checked)}
                    />
                    <Label htmlFor="email-notifications">Email Notifications</Label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="browser-notifications"
                      checked={formState.notifications.browser}
                      onCheckedChange={(checked) => updateNestedFormState('notifications', 'browser', checked)}
                    />
                    <Label htmlFor="browser-notifications">Browser Notifications</Label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="sms-notifications"
                      checked={formState.notifications.sms}
                      onCheckedChange={(checked) => updateNestedFormState('notifications', 'sms', checked)}
                    />
                    <Label htmlFor="sms-notifications">SMS Notifications</Label>
                  </div>
                </div>
              </div>
              
              <Separator />
              
              <div className="space-y-4">
                <h3 className="text-base font-medium">Notification Preferences</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-y-4">
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="critical-only"
                      checked={formState.notifications.criticalOnly}
                      onCheckedChange={(checked) => updateNestedFormState('notifications', 'criticalOnly', checked)}
                    />
                    <Label htmlFor="critical-only">High Severity Alerts Only</Label>
                  </div>
                </div>
                <div className="text-sm text-slate-500 dark:text-slate-400">
                  <p>When enabled, you will only receive notifications for high severity anomalies.</p>
                </div>
              </div>
            </CardContent>
            <CardFooter>
              <Button className="ml-auto">
                <Save className="h-4 w-4 mr-2" />
                Save Preferences
              </Button>
            </CardFooter>
          </Card>
        </TabsContent>

        {/* Preferences Tab */}
        <TabsContent value="preferences">
          <Card>
            <CardHeader>
              <CardTitle>Display Preferences</CardTitle>
              <CardDescription>
                Customize your CellNetGuard interface and user experience
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="space-y-4">
                <h3 className="text-base font-medium">Interface Settings</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-y-4">
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="dark-mode"
                      checked={formState.preferences.darkMode}
                      onCheckedChange={(checked) => updateNestedFormState('preferences', 'darkMode', checked)}
                    />
                    <Label htmlFor="dark-mode">Dark Mode</Label>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="compact-view"
                      checked={formState.preferences.compactView}
                      onCheckedChange={(checked) => updateNestedFormState('preferences', 'compactView', checked)}
                    />
                    <Label htmlFor="compact-view">Compact View</Label>
                  </div>
                </div>
              </div>
              
              <Separator />
              
              <div className="space-y-4">
                <h3 className="text-base font-medium">Data Refresh Settings</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-y-4">
                  <div className="flex items-center space-x-2">
                    <Switch
                      id="auto-refresh"
                      checked={formState.preferences.autoRefresh}
                      onCheckedChange={(checked) => updateNestedFormState('preferences', 'autoRefresh', checked)}
                    />
                    <Label htmlFor="auto-refresh">Auto-Refresh Dashboard</Label>
                  </div>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="refresh-interval">Refresh Interval (minutes)</Label>
                  <Input
                    id="refresh-interval"
                    type="number"
                    min="1"
                    max="60"
                    value={formState.preferences.refreshInterval}
                    onChange={(e) => updateNestedFormState('preferences', 'refreshInterval', parseInt(e.target.value))}
                    className="max-w-[120px]"
                    disabled={!formState.preferences.autoRefresh}
                  />
                </div>
              </div>
            </CardContent>
            <CardFooter>
              <Button className="ml-auto">
                <Save className="h-4 w-4 mr-2" />
                Save Preferences
              </Button>
            </CardFooter>
          </Card>
        </TabsContent>

        <TabsContent value="network-rules">
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Live monitor IP filtering</CardTitle>
                <CardDescription>
                  These lists filter traffic analyzed by the live monitor; they do not block network traffic.
                  Blacklist entries take priority. When the whitelist has entries, a flow is analyzed only if
                  either endpoint is listed.
                </CardDescription>
              </CardHeader>
              {rulesError && (
                <CardContent className="pt-0">
                  <p className="text-sm text-destructive" role="alert">{rulesError}</p>
                </CardContent>
              )}
            </Card>
            {renderIPRuleList("blacklist", "Blacklist (deny list)", "Flows containing these IP addresses are excluded.")}
            {renderIPRuleList("whitelist", "Whitelist (allow list)", "When non-empty, only flows containing these IPs are analyzed.")}
          </div>
        </TabsContent>
      </Tabs>
    </PageContainer>
  );
};

export default Settings;
