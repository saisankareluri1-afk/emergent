import React, { useState, useEffect } from 'react';
import './App.css';
import { BrowserRouter, Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { Alert, AlertDescription } from './components/ui/alert';
import { toast, Toaster } from 'sonner';
import { Search, MapPin, DollarSign, Clock, Star, Upload, User, LogOut, Briefcase, Zap } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = React.createContext();

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionToken, setSessionToken] = useState(null);

  const checkExistingSession = async () => {
    const token = localStorage.getItem('session_token');
    if (token) {
      try {
        const response = await axios.get(`${API}/auth/me`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setUser(response.data);
        setSessionToken(token);
      } catch (error) {
        localStorage.removeItem('session_token');
      }
    }
    setLoading(false);
  };

  const processSessionId = async (sessionId) => {
    try {
      setLoading(true);
      const response = await axios.post(`${API}/auth/session?session_id=${sessionId}`);
      const { session_token, user_id } = response.data;
      
      localStorage.setItem('session_token', session_token);
      setSessionToken(session_token);
      
      // Get user data
      const userResponse = await axios.get(`${API}/auth/me`, {
        headers: { Authorization: `Bearer ${session_token}` }
      });
      
      setUser(userResponse.data);
      toast.success('Login successful!');
    } catch (error) {
      toast.error('Authentication failed');
      console.error('Auth error:', error);
    } finally {
      setLoading(false);
    }
  };

  const logout = async () => {
    try {
      if (sessionToken) {
        await axios.post(`${API}/auth/logout`, {}, {
          headers: { Authorization: `Bearer ${sessionToken}` }
        });
      }
    } catch (error) {
      console.error('Logout error:', error);
    }
    
    localStorage.removeItem('session_token');
    setUser(null);
    setSessionToken(null);
    toast.success('Logged out successfully');
  };

  useEffect(() => {
    checkExistingSession();
  }, []);

  return (
    <AuthContext.Provider value={{ 
      user, 
      setUser, 
      loading, 
      sessionToken, 
      processSessionId, 
      logout,
      isAuthenticated: !!user 
    }}>
      {children}
    </AuthContext.Provider>
  );
};

const useAuth = () => {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
};

// Components
const LoadingSpinner = () => (
  <div className="flex items-center justify-center min-h-screen">
    <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
  </div>
);

const LandingPage = () => {
  const { processSessionId } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    // Check for session_id in URL fragment
    const fragment = location.hash;
    if (fragment.includes('session_id=')) {
      const sessionId = fragment.split('session_id=')[1].split('&')[0];
      processSessionId(sessionId).then(() => {
        // Clean URL and navigate to dashboard
        window.history.replaceState({}, document.title, window.location.pathname);
        navigate('/dashboard');
      });
    }
  }, [location, processSessionId, navigate]);

  const handleLogin = () => {
    const redirectUrl = `${window.location.origin}/dashboard`;
    window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50">
      {/* Header */}
      <header className="border-b bg-white/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="container mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-2">
            <Zap className="h-8 w-8 text-blue-600" />
            <span className="text-2xl font-bold text-gray-900">SwiftHire</span>
          </div>
          <Button 
            onClick={handleLogin}
            data-testid="login-btn"
            className="bg-blue-600 hover:bg-blue-700"
          >
            Get Started
          </Button>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-20 text-center">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-5xl md:text-6xl font-bold text-gray-900 mb-6 leading-tight">
            Find, tailor, and track the right jobs in
            <span className="text-blue-600 block">minutes—not months</span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
            AI-powered job intelligence that shows you exactly why each role matches your profile, 
            then helps you apply with perfectly tailored materials.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center items-center">
            <Button 
              onClick={handleLogin}
              size="lg"
              data-testid="hero-get-started-btn"
              className="bg-blue-600 hover:bg-blue-700 px-8 py-3 text-lg"
            >
              Start Finding Perfect Jobs
            </Button>
            <p className="text-sm text-gray-500">✨ Free to start • No credit card required</p>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="container mx-auto px-4 py-16">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-gray-900 mb-4">Why SwiftHire Works Better</h2>
          <p className="text-lg text-gray-600">Beat incumbent tools on speed, relevance, and clarity</p>
        </div>
        
        <div className="grid md:grid-cols-3 gap-8">
          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow">
            <CardHeader>
              <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4">
                <Clock className="h-6 w-6 text-blue-600" />
              </div>
              <CardTitle>60-Second Match Discovery</CardTitle>
            </CardHeader>
            <CardContent>
              <CardDescription className="text-base">
                Upload your resume and see 10 perfect-fit roles in under a minute. 
                Our AI analyzes skills, experience, and preferences instantly.
              </CardDescription>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow">
            <CardHeader>
              <div className="w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mb-4">
                <Star className="h-6 w-6 text-green-600" />
              </div>
              <CardTitle>Transparent Explanations</CardTitle>
            </CardHeader>
            <CardContent>
              <CardDescription className="text-base">
                Every recommendation shows exactly why it's a match: skill overlaps, 
                missing skills, seniority fit, and location compatibility.
              </CardDescription>
            </CardContent>
          </Card>

          <Card className="border-0 shadow-lg hover:shadow-xl transition-shadow">
            <CardHeader>
              <div className="w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mb-4">
                <Briefcase className="h-6 w-6 text-purple-600" />
              </div>
              <CardTitle>One-Click Application Prep</CardTitle>
            </CardHeader>
            <CardContent>
              <CardDescription className="text-base">
                Generate tailored resumes, cover letters, and talking points for each role 
                in seconds. Stay truthful while highlighting your best fit.
              </CardDescription>
            </CardContent>
          </Card>
        </div>
      </section>

      {/* CTA Footer */}
      <section className="bg-blue-600 text-white">
        <div className="container mx-auto px-4 py-16 text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to accelerate your job search?</h2>
          <p className="text-xl mb-8 text-blue-100">Join thousands finding better opportunities faster</p>
          <Button 
            onClick={handleLogin}
            size="lg" 
            variant="secondary"
            data-testid="cta-get-started-btn"
            className="bg-white text-blue-600 hover:bg-gray-100 px-8 py-3 text-lg"
          >
            Get Started Now
          </Button>
        </div>
      </section>
    </div>
  );
};

const Dashboard = () => {
  const { user, logout, sessionToken } = useAuth();
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [resumeUploaded, setResumeUploaded] = useState(false);
  const [activeTab, setActiveTab] = useState('jobs');

  const fetchJobs = async (query = '') => {
    if (!sessionToken) return;
    
    setLoading(true);
    const startTime = performance.now();
    
    try {
      const endpoint = query ? 
        `${API}/jobs/search?query=${encodeURIComponent(query)}` : 
        `${API}/jobs/recommendations`;
        
      const response = await axios.get(endpoint, {
        headers: { Authorization: `Bearer ${sessionToken}` }
      });
      
      const loadTime = performance.now() - startTime;
      setJobs(response.data.matches || []);
      
      // Show performance info if slow
      if (loadTime > 1000) {
        toast.info(`Search took ${(loadTime/1000).toFixed(1)}s`);
      }
    } catch (error) {
      toast.error('Failed to fetch jobs');
      console.error('Jobs fetch error:', error);
    }
    setLoading(false);
  };

  const handleResumeUpload = async (file) => {
    if (!file || !sessionToken) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    setLoading(true);
    try {
      await axios.post(`${API}/resume/upload`, formData, {
        headers: { 
          Authorization: `Bearer ${sessionToken}`,
          'Content-Type': 'multipart/form-data'
        }
      });
      
      setResumeUploaded(true);
      toast.success('Resume uploaded and parsed successfully!');
      
      // Refresh job recommendations
      fetchJobs();
    } catch (error) {
      toast.error('Failed to upload resume');
      console.error('Resume upload error:', error);
    }
    setLoading(false);
  };

  const handleSearch = (e) => {
    e.preventDefault();
    fetchJobs(searchQuery);
  };

  useEffect(() => {
    if (user && sessionToken) {
      fetchJobs();
      setResumeUploaded(!!user.resume_parsed_json?.skills?.length);
    }
  }, [user, sessionToken]);

  if (!user) return <LoadingSpinner />;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b">
        <div className="container mx-auto px-4 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-2">
            <Zap className="h-8 w-8 text-blue-600" />
            <span className="text-2xl font-bold text-gray-900">SwiftHire</span>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              {user.picture && (
                <img src={user.picture} alt="Profile" className="w-8 h-8 rounded-full" />
              )}
              <span className="text-sm text-gray-700">{user.name}</span>
            </div>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={logout}
              data-testid="logout-btn"
            >
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-4 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-3 mb-8">
            <TabsTrigger value="jobs" data-testid="jobs-tab">Job Search</TabsTrigger>
            <TabsTrigger value="profile" data-testid="profile-tab">Profile</TabsTrigger>
            <TabsTrigger value="admin" data-testid="admin-tab">Performance</TabsTrigger>
          </TabsList>
          
          <TabsContent value="jobs">
            {/* Search Bar */}
            <form onSubmit={handleSearch} className="mb-8">
              <div className="flex gap-4">
                <Input
                  placeholder="Search jobs by title, company, or skills..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="flex-1"
                  data-testid="job-search-input"
                />
                <Button type="submit" data-testid="search-btn">
                  <Search className="h-4 w-4 mr-2" />
                  Search
                </Button>
              </div>
            </form>

            {/* Upload Resume Prompt */}
            {!resumeUploaded && (
              <Alert className="mb-6">
                <Upload className="h-4 w-4" />
                <AlertDescription>
                  Upload your resume to get personalized job matches and better recommendations.
                </AlertDescription>
              </Alert>
            )}

            {/* Jobs List */}
            {loading ? (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
                <p className="mt-4 text-gray-600">Finding perfect matches...</p>
              </div>
            ) : (
              <div className="space-y-6" data-testid="jobs-list">
                {jobs.length === 0 ? (
                  <Card className="text-center py-12">
                    <CardContent>
                      <Briefcase className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                      <p className="text-gray-600">No jobs found. Try adjusting your search or upload your resume for personalized matches.</p>
                    </CardContent>
                  </Card>
                ) : (
                  jobs.map((match, index) => (
                    <JobCard key={match.job.id || index} match={match} />
                  ))
                )}
              </div>
            )}
          </TabsContent>
          
          <TabsContent value="profile">
            <div className="grid md:grid-cols-2 gap-8">
              {/* Profile Info */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <User className="h-5 w-5 mr-2" />
                    Profile Information
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <label className="text-sm font-medium text-gray-700">Name</label>
                    <p className="text-gray-900">{user.name}</p>
                  </div>
                  <div>
                    <label className="text-sm font-medium text-gray-700">Email</label>
                    <p className="text-gray-900">{user.email}</p>
                  </div>
                  {user.resume_parsed_json?.personal_info && (
                    <div>
                      <label className="text-sm font-medium text-gray-700">Location</label>
                      <p className="text-gray-900">
                        {user.resume_parsed_json.personal_info.location || 'Not specified'}
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Resume Upload */}
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Upload className="h-5 w-5 mr-2" />
                    Resume
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <input
                      type="file"
                      accept=".pdf"
                      onChange={(e) => handleResumeUpload(e.target.files[0])}
                      className="hidden"
                      id="resume-upload"
                      data-testid="resume-upload-input"
                    />
                    <label 
                      htmlFor="resume-upload"
                      className="cursor-pointer inline-flex items-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50"
                      data-testid="resume-upload-btn"
                    >
                      <Upload className="h-4 w-4 mr-2" />
                      {resumeUploaded ? 'Update Resume' : 'Upload Resume (PDF)'}
                    </label>
                    
                    {resumeUploaded && user.resume_parsed_json?.skills && (
                      <div>
                        <label className="text-sm font-medium text-gray-700 block mb-2">
                          Extracted Skills
                        </label>
                        <div className="flex flex-wrap gap-2">
                          {user.resume_parsed_json.skills.slice(0, 10).map((skill, idx) => (
                            <Badge key={idx} variant="secondary">{skill}</Badge>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
          
          <TabsContent value="admin">
            <AdminDashboard sessionToken={sessionToken} />
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
};

const AdminDashboard = ({ sessionToken }) => {
  const [perfStats, setPerfStats] = useState(null);
  const [complianceStats, setComplianceStats] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchStats = async () => {
    if (!sessionToken) return;
    
    setLoading(true);
    try {
      const [perfResponse, complianceResponse] = await Promise.all([
        axios.get(`${API}/admin/performance`, {
          headers: { Authorization: `Bearer ${sessionToken}` }
        }),
        axios.get(`${API}/admin/compliance`, {
          headers: { Authorization: `Bearer ${sessionToken}` }
        })
      ]);
      
      setPerfStats(perfResponse.data);
      setComplianceStats(complianceResponse.data);
    } catch (error) {
      toast.error('Failed to fetch admin stats');
      console.error('Admin stats error:', error);
    }
    setLoading(false);
  };

  useEffect(() => {
    fetchStats();
    const interval = setInterval(fetchStats, 30000); // Update every 30 seconds
    return () => clearInterval(interval);
  }, [sessionToken]);

  if (loading && !perfStats) {
    return (
      <div className="text-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
        <p className="mt-2 text-gray-600">Loading performance metrics...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-900">Performance Dashboard</h2>
        <Button onClick={fetchStats} variant="outline" size="sm" data-testid="refresh-stats-btn">
          Refresh
        </Button>
      </div>

      {/* Performance Metrics */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <Zap className="h-5 w-5 mr-2 text-blue-600" />
              Cache Performance
            </CardTitle>
          </CardHeader>
          <CardContent>
            {perfStats?.cache ? (
              <div className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-600">Status</span>
                  <Badge variant={perfStats.cache.connected ? "default" : "destructive"}>
                    {perfStats.cache.connected ? "Connected" : "Disconnected"}
                  </Badge>
                </div>
                
                {perfStats.cache.connected && (
                  <>
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Memory Used</span>
                      <span className="font-medium">{perfStats.cache.used_memory}</span>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Hit Rate</span>
                      <span className="font-medium">{perfStats.cache.hit_rate.toFixed(1)}%</span>
                    </div>
                    
                    <div className="flex justify-between items-center">
                      <span className="text-sm text-gray-600">Total Commands</span>
                      <span className="font-medium">{perfStats.cache.total_commands_processed}</span>
                    </div>
                  </>
                )}
              </div>
            ) : (
              <p className="text-gray-500">Cache stats not available</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <Clock className="h-5 w-5 mr-2 text-green-600" />
              API Performance
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <span className="text-sm text-gray-600">Total Requests</span>
                <span className="font-medium">{perfStats?.performance?.total_requests || 0}</span>
              </div>
              
              {perfStats?.performance?.slow_queries?.length > 0 && (
                <div>
                  <p className="text-sm text-gray-600 mb-2">Recent Slow Queries:</p>
                  <div className="space-y-2">
                    {perfStats.performance.slow_queries.slice(0, 3).map((query, idx) => (
                      <div key={idx} className="text-xs bg-yellow-50 p-2 rounded">
                        <div className="font-medium">{query.endpoint}</div>
                        <div className="text-gray-600">{(query.duration * 1000).toFixed(0)}ms</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              {(!perfStats?.performance?.slow_queries || perfStats.performance.slow_queries.length === 0) && (
                <div className="text-green-600 text-sm">
                  ✅ All queries performing well (&lt;1s)
                </div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Compliance Metrics */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center">
            <MapPin className="h-5 w-5 mr-2 text-purple-600" />
            Compliance Status
          </CardTitle>
        </CardHeader>
        <CardContent>
          {complianceStats ? (
            <div className="grid md:grid-cols-3 gap-6">
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Blocked Domains</h4>
                <div className="space-y-2">
                  {complianceStats.blocked_domains.map((domain, idx) => (
                    <Badge key={idx} variant="destructive" className="mr-2 mb-2">
                      {domain}
                    </Badge>
                  ))}
                </div>
              </div>
              
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Whitelisted Domains</h4>
                <div className="space-y-2">
                  {complianceStats.whitelisted_domains.map((domain, idx) => (
                    <Badge key={idx} variant="outline" className="mr-2 mb-2 border-green-200 text-green-700">
                      {domain}
                    </Badge>
                  ))}
                </div>
              </div>
              
              <div>
                <h4 className="font-medium text-gray-900 mb-3">Recent Activity</h4>
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span className="text-sm text-gray-600">Total Decisions</span>
                    <span className="font-medium">{complianceStats.total_decisions}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-gray-600">Allowed</span>
                    <span className="font-medium text-green-600">{complianceStats.allowed_count}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-gray-600">Blocked</span>
                    <span className="font-medium text-red-600">{complianceStats.blocked_count}</span>
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-gray-500">Compliance stats not available</p>
          )}
        </CardContent>
      </Card>

      {/* Performance Tips */}
      <Alert>
        <Zap className="h-4 w-4" />
        <AlertDescription>
          <strong>Performance Targets:</strong> API responses &lt;500ms median, page loads &lt;2.5s p95.
          Cache hit rates &gt;80% indicate good performance. Monitor slow queries for optimization opportunities.
        </AlertDescription>
      </Alert>
    </div>
  );
};

const JobCard = ({ match }) => {
  const { job, score, explanation } = match;
  
  return (
    <Card className="hover:shadow-lg transition-shadow" data-testid="job-card">
      <CardHeader>
        <div className="flex justify-between items-start">
          <div className="flex-1">
            <CardTitle className="text-xl mb-2" data-testid="job-title">
              {job.title}
            </CardTitle>
            <CardDescription className="text-lg font-medium text-gray-900" data-testid="job-company">
              {job.company}
            </CardDescription>
          </div>
          <div className="text-right">
            <div className="flex items-center mb-2">
              <Star className="h-4 w-4 text-yellow-400 mr-1" />
              <span className="font-bold text-lg" data-testid="match-score">
                {Math.round((explanation.overall_score || score) * 100)}%
              </span>
            </div>
            <Badge variant="secondary">Match</Badge>
          </div>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Job Details */}
        <div className="flex flex-wrap gap-4 text-sm text-gray-600">
          {job.location_norm && (
            <div className="flex items-center" data-testid="job-location">
              <MapPin className="h-4 w-4 mr-1" />
              {job.location_norm}
            </div>
          )}
          {job.remote_flag && (
            <Badge variant="outline" className="text-green-600 border-green-200">
              Remote
            </Badge>
          )}
          {(job.salary_min || job.salary_max) && (
            <div className="flex items-center" data-testid="job-salary">
              <DollarSign className="h-4 w-4 mr-1" />
              {job.salary_min && job.salary_max 
                ? `$${(job.salary_min/1000).toFixed(0)}k - $${(job.salary_max/1000).toFixed(0)}k`
                : job.salary_min ? `$${(job.salary_min/1000).toFixed(0)}k+`
                : `Up to $${(job.salary_max/1000).toFixed(0)}k`
              }
            </div>
          )}
        </div>

        {/* Skills */}
        {job.skills_extracted?.length > 0 && (
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">Required Skills:</p>
            <div className="flex flex-wrap gap-2">
              {job.skills_extracted.slice(0, 6).map((skill, idx) => {
                const isMatch = explanation.skill_matches?.includes(skill);
                return (
                  <Badge 
                    key={idx} 
                    variant={isMatch ? "default" : "outline"}
                    className={isMatch ? "bg-green-100 text-green-800 border-green-200" : ""}
                    data-testid={`skill-${skill.toLowerCase().replace(/\s+/g, '-')}`}
                  >
                    {skill}
                  </Badge>
                );
              })}
            </div>
          </div>
        )}

        {/* Match Explanation */}
        {explanation.summary && (
          <div className="bg-blue-50 p-4 rounded-lg">
            <p className="text-sm font-medium text-blue-900 mb-2">Why this is a good match:</p>
            <p className="text-sm text-blue-800" data-testid="match-explanation">
              {explanation.summary}
            </p>
            
            {explanation.pros?.length > 0 && (
              <div className="mt-3">
                <p className="text-xs font-medium text-green-700 mb-1">Strengths:</p>
                <ul className="text-xs text-green-600 space-y-1">
                  {explanation.pros.slice(0, 2).map((pro, idx) => (
                    <li key={idx}>• {pro}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Description */}
        {job.description_clean && (
          <div>
            <p className="text-sm text-gray-600 line-clamp-3">
              {job.description_clean}
            </p>
          </div>
        )}

        {/* Actions */}
        <div className="flex gap-3 pt-4">
          <Button 
            className="flex-1" 
            data-testid="view-details-btn"
            onClick={() => toast.info('Job details coming soon!')}
          >
            View Details
          </Button>
          <Button 
            variant="outline" 
            data-testid="save-job-btn"
            onClick={() => toast.success('Job saved!')}
          >
            Save Job
          </Button>
        </div>
      </CardContent>
    </Card>
  );
};

// Main App Component
const AppContent = () => {
  const { user, loading, isAuthenticated } = useAuth();
  
  if (loading) {
    return <LoadingSpinner />;
  }
  
  return (
    <Routes>
      <Route 
        path="/" 
        element={isAuthenticated ? <Dashboard /> : <LandingPage />} 
      />
      <Route 
        path="/dashboard" 
        element={isAuthenticated ? <Dashboard /> : <LandingPage />} 
      />
    </Routes>
  );
};

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <AuthProvider>
          <AppContent />
          <Toaster position="top-right" />
        </AuthProvider>
      </BrowserRouter>
    </div>
  );
}

export default App;