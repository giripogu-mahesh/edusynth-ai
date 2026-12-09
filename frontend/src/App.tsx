
import { useState, useEffect } from 'react';
import type { DatabaseCourseSummary, CourseBlueprint, DashboardStats, QuizAttempt } from './types';
import { API_BASE_URL } from './config';
import { CourseGenerator } from './components/CourseGenerator';
import { CourseViewer } from './components/CourseViewer';
import { Auth } from './components/Auth';
import { ErrorBoundary } from './components/ErrorBoundary';
import { supabase, mockAuth, useMockAuth } from './supabase';
import { 
  GraduationCap, 
  Plus, 
  Calendar, 
  Database, 
  AlertTriangle, 
  LogOut, 
  Search, 
  Trophy, 
  CheckCircle2, 
  BookOpen,
  Trash2,
  Clock,
  Flame
} from 'lucide-react';

interface CourseWithPercentage extends DatabaseCourseSummary {
  percentage?: number;
}

const renderSnippet = (text: string, query: string) => {
  if (!text || !query) return '';
  const idx = text.toLowerCase().indexOf(query.toLowerCase());
  if (idx === -1) {
    return text.length > 140 ? text.substring(0, 140) + '...' : text;
  }
  
  const start = Math.max(0, idx - 60);
  const end = Math.min(text.length, idx + query.length + 80);
  let snippet = text.substring(start, end);
  if (start > 0) snippet = '...' + snippet;
  if (end < text.length) snippet = snippet + '...';
  
  const regex = new RegExp(`(${query.replace(/[-\/\\^$*+?.()|[\]{}]/g, '\\$&')})`, 'gi');
  const parts = snippet.split(regex);
  
  return (
    <span>
      {parts.map((part, i) => 
        part.toLowerCase() === query.toLowerCase() 
          ? <mark key={i} style={{ backgroundColor: 'rgba(234, 179, 8, 0.3)', color: '#fbbf24', padding: '2px 4px', borderRadius: '2px', fontWeight: 600 }}>{part}</mark>
          : part
      )}
    </span>
  );
};

function App() {
  const [user, setUser] = useState<any>(null);
  const [view, setView] = useState<'dashboard' | 'generator' | 'viewer'>('dashboard');
  const [courses, setCourses] = useState<CourseWithPercentage[]>([]);
  const [currentCourse, setCurrentCourse] = useState<CourseBlueprint | null>(null);
  const [loadingCourses, setLoadingCourses] = useState(false);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [showHistoryModal, setShowHistoryModal] = useState(false);
  const [showAttemptModal, setShowAttemptModal] = useState(false);
  const [selectedAttempt, setSelectedAttempt] = useState<QuizAttempt | null>(null);
  const [attemptQuestions, setAttemptQuestions] = useState<any[]>([]);
  const [loadingAttemptQuiz, setLoadingAttemptQuiz] = useState(false);
  const [lessonSearchResults, setLessonSearchResults] = useState<any[]>([]);
  const [isSearchingContent, setIsSearchingContent] = useState(false);

  // Fetch dashboard stats from FastAPI
  const fetchStats = async (uid: string) => {
    if (!uid) return;
    try {
      const d = new Date();
      const localDate = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
      const response = await fetch(`${API_BASE_URL}/api/dashboard/stats/${uid}?local_date=${localDate}`);
      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (err) {
      console.error('Failed to fetch dashboard stats:', err);
    }
  };

  // Fetch course list and merge each course's completion progress
  const fetchCourses = async (uid: string) => {
    if (!uid) return;
    setLoadingCourses(true);
    setError(null);
    try {
      fetchStats(uid);
      const response = await fetch(`${API_BASE_URL}/api/courses?user_id=${encodeURIComponent(uid)}`);
      if (!response.ok) {
        const errorData = await response.json().catch(() => null);
        throw new Error(errorData?.detail || `Failed to retrieve course list (Status: ${response.status}).`);
      }
      const data = await response.json();
      
      // Pull percentages in parallel
      const coursesWithProgress = await Promise.all(
        data.map(async (course: any) => {
          try {
            const progRes = await fetch(`${API_BASE_URL}/api/courses/${course.id}/progress/${uid}`);
            if (progRes.ok) {
              const progData = await progRes.json();
              return { ...course, percentage: progData.percentage || 0 };
            }
          } catch (e) {
            console.error('Failed to load course progress:', e);
          }
          return { ...course, percentage: 0 };
        })
      );
      
      setCourses(coursesWithProgress);
    } catch (err: any) {
      console.error(err);
      setError(err.message || 'Could not connect to the backend server.');
    } finally {
      setLoadingCourses(false);
    }
  };

  // Global search content trigger (Option C)
  useEffect(() => {
    if (!searchQuery.trim()) {
      setLessonSearchResults([]);
      return;
    }

    const delayDebounce = setTimeout(async () => {
      setIsSearchingContent(true);
      try {
        const res = await fetch(`${API_BASE_URL}/api/search?q=${encodeURIComponent(searchQuery)}`);
        if (res.ok) {
          const data = await res.json();
          setLessonSearchResults(data);
        }
      } catch (err) {
        console.error('Failed to search lesson content:', err);
      } finally {
        setIsSearchingContent(false);
      }
    }, 300);

    return () => clearTimeout(delayDebounce);
  }, [searchQuery]);

  // Auth handler check on mount
  useEffect(() => {
    if (useMockAuth) {
      const sessionUser = mockAuth.getCurrentUser();
      if (sessionUser) {
        setUser(sessionUser);
        fetchCourses(sessionUser.id);
      }
    } else {
      supabase!.auth.getSession().then(({ data: { session } }) => {
        if (session?.user) {
          setUser(session.user);
          fetchCourses(session.user.id);
        }
      });

      const { data: { subscription } } = supabase!.auth.onAuthStateChange((_event, session) => {
        if (session?.user) {
          setUser(session.user);
          fetchCourses(session.user.id);
        } else {
          setUser(null);
          setCourses([]);
        }
      });

      return () => subscription.unsubscribe();
    }
  }, []);

  // Fetch course chapters/lessons and navigate to viewer
  const handleLoadCourseDetail = async (courseId: string, targetLessonId?: string) => {
    setLoadingDetail(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/api/courses/${courseId}`);
      if (!response.ok) {
        throw new Error('Failed to retrieve course details.');
      }
      const data = await response.json();
      if (targetLessonId) {
        data.initial_lesson_id = targetLessonId;
      }
      setCurrentCourse(data);
      setView('viewer');
    } catch (err: any) {
      console.error(err);
      alert(err.message || 'Failed to open course details.');
    } finally {
      setLoadingDetail(false);
    }
  };

  const handleCourseGenerated = (courseId: string) => {
    if (user) {
      fetchCourses(user.id);
    }
    handleLoadCourseDetail(courseId);
  };

  const handleDeleteCourse = async (e: React.MouseEvent, courseId: string, courseTitle: string) => {
    e.stopPropagation(); // Prevent opening the course detail view when clicking delete
    
    if (!window.confirm(`Are you sure you want to permanently delete the course "${courseTitle}"?`)) {
      return;
    }
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/courses/${courseId}`, {
        method: 'DELETE',
      });
      
      if (!response.ok) {
        throw new Error('Failed to delete the course.');
      }
      
      // Update state to remove course
      setCourses(prev => prev.filter(c => c.id !== courseId));
    } catch (err: any) {
      console.error(err);
      alert(err.message || 'Error occurred while deleting the course.');
    }
  };

  const handleLogout = async () => {
    if (useMockAuth) {
      await mockAuth.signOut();
    } else {
      await supabase!.auth.signOut();
    }
    setUser(null);
    setCourses([]);
    setCurrentCourse(null);
    setStats(null);
    setLessonSearchResults([]);
    setView('dashboard');
  };

  const handleViewQuizAttempt = async (attempt: QuizAttempt) => {
    setSelectedAttempt(attempt);
    setShowAttemptModal(true);
    setLoadingAttemptQuiz(true);
    setAttemptQuestions([]);
    try {
      const response = await fetch(`${API_BASE_URL}/api/modules/${attempt.module_id}/quiz`);
      if (response.ok) {
        const data = await response.json();
        setAttemptQuestions(data);
      }
    } catch (err) {
      console.error('Failed to load quiz details:', err);
    } finally {
      setLoadingAttemptQuiz(false);
    }
  };

  const handleDeleteQuizAttempt = async (e: React.MouseEvent, attemptId: string) => {
    e.stopPropagation(); // prevent opening the quiz modal
    if (!window.confirm("Are you sure you want to permanently delete this quiz attempt score from your history?")) {
      return;
    }
    try {
      const response = await fetch(`${API_BASE_URL}/api/quizzes/attempts/${attemptId}`, {
        method: 'DELETE',
      });
      if (response.ok) {
        // Remove from local stats state
        setStats(prev => {
          if (!prev) return null;
          return {
            ...prev,
            quiz_attempts: prev.quiz_attempts.filter(att => att.id !== attemptId)
          };
        });
      } else {
        alert("Failed to delete the quiz attempt.");
      }
    } catch (err) {
      console.error("Failed to delete quiz attempt:", err);
      alert("Error occurred while deleting quiz attempt.");
    }
  };

  const formatDate = (dateStr: string) => {
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' });
    } catch {
      return dateStr;
    }
  };

  // Filter courses by search query and sort by last accessed time
  const filteredCourses = courses.filter(course => {
    const query = searchQuery.toLowerCase();
    const titleMatch = course.title.toLowerCase().includes(query);
    const descMatch = course.description?.toLowerCase().includes(query) || false;
    return titleMatch || descMatch;
  }).sort((a, b) => {
    const tA = new Date(a.last_accessed_at || a.created_at).getTime();
    const tB = new Date(b.last_accessed_at || b.created_at).getTime();
    return tB - tA;
  });

  // Calculate high level dashboard stats
  const totalCourses = courses.length;
  const completedCourses = courses.filter(c => c.percentage === 100).length;
  const avgProgress = totalCourses > 0 
    ? Math.round(courses.reduce((acc, curr) => acc + (curr.percentage || 0), 0) / totalCourses) 
    : 0;

  if (!user) {
    return <Auth onAuthSuccess={(usr) => {
      setUser(usr);
      fetchCourses(usr.id);
    }} />;
  }

  return (
    <div>
      {/* Navigation Header */}
      <header className="navbar">
        <div className="nav-brand" onClick={() => setView('dashboard')}>
          <GraduationCap size={28} style={{ color: '#3b82f6' }} />
          <span>EduSynth AI</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1.5rem' }}>
          <div className="nav-links">
            <button 
              className={`nav-link ${view === 'dashboard' ? 'active' : ''}`}
              onClick={() => {
                setView('dashboard');
                fetchCourses(user.id);
              }}
            >
              Dashboard
            </button>
            <button 
              className={`nav-link ${view === 'generator' ? 'active' : ''}`}
              onClick={() => setView('generator')}
            >
              + Generate Course
            </button>
          </div>
          <div style={{ 
            display: 'flex', 
            alignItems: 'center', 
            gap: '0.75rem', 
            paddingLeft: '1.5rem', 
            borderLeft: '1px solid var(--border-color)' 
          }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>{user.email.split('@')[0]}</span>
              <span style={{ fontSize: '0.7rem', color: 'var(--text-secondary)' }}>Student</span>
            </div>
            <button 
              onClick={handleLogout} 
              className="btn btn-secondary"
              style={{ padding: '0.5rem 0.75rem', display: 'flex', alignItems: 'center', gap: '0.4rem' }}
              title="Logout"
            >
              <LogOut size={16} />
              <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>Logout</span>
            </button>
          </div>
        </div>
      </header>

      {/* Main Workspace Layout */}
      <main className="container">
        <ErrorBoundary>
        {error && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: '1rem',
            padding: '1.25rem',
            borderRadius: 'var(--radius-md)',
            backgroundColor: 'var(--error-bg)',
            border: '1px solid var(--error-border)',
            color: 'var(--error)',
            marginBottom: '2rem'
          }}>
            <AlertTriangle size={24} />
            <div>
              <h4 style={{ fontWeight: 700, marginBottom: '0.25rem' }}>Connection Error</h4>
              <p style={{ fontSize: '0.9rem', color: 'var(--text-primary)' }}>{error}</p>
              <button 
                className="btn btn-secondary" 
                style={{ marginTop: '0.75rem', padding: '0.4rem 0.8rem', fontSize: '0.8rem' }}
                onClick={() => fetchCourses(user.id)}
              >
                Retry Connection
              </button>
            </div>
          </div>
        )}

        {view === 'dashboard' && (
          <div>
            {/* Stats Dashboard Grid */}
            <div style={{ 
              display: 'grid', 
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', 
              gap: '1.25rem', 
              marginBottom: '2.5rem' 
            }}>
              <div className="glass-card" style={{ padding: '1.25rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ backgroundColor: 'rgba(59,130,246,0.1)', color: 'var(--primary)', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <BookOpen size={24} />
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>ACTIVE COURSES</span>
                  <h3 style={{ fontSize: '1.5rem', fontWeight: 800 }}>{totalCourses}</h3>
                </div>
              </div>
              <div className="glass-card" style={{ padding: '1.25rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ backgroundColor: 'rgba(16,185,129,0.1)', color: 'var(--success)', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <CheckCircle2 size={24} />
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>COMPLETED</span>
                  <h3 style={{ fontSize: '1.5rem', fontWeight: 800 }}>{completedCourses}</h3>
                </div>
              </div>
              <div className="glass-card" style={{ padding: '1.25rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ backgroundColor: 'rgba(139,92,246,0.1)', color: '#8b5cf6', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <Trophy size={24} />
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>AVERAGE PROGRESS</span>
                  <h3 style={{ fontSize: '1.5rem', fontWeight: 800 }}>{avgProgress}%</h3>
                </div>
              </div>
              <div 
                className="glass-card" 
                onClick={() => setShowHistoryModal(true)}
                style={{ 
                  padding: '1.25rem', 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '1rem',
                  cursor: 'pointer',
                  transition: 'transform 0.2s, border-color 0.2s'
                }}
                onMouseEnter={e => {
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.borderColor = 'var(--warning)';
                }}
                onMouseLeave={e => {
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.borderColor = 'var(--border-color)';
                }}
              >
                <div style={{ backgroundColor: 'rgba(245,158,11,0.1)', color: 'var(--warning)', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <Clock size={24} />
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>STUDY TIME (TODAY)</span>
                  <h3 style={{ fontSize: '1.5rem', fontWeight: 800 }}>
                    {stats ? Math.round(stats.total_study_time_seconds / 60) : 0} mins
                  </h3>
                </div>
              </div>
              <div className="glass-card" style={{ padding: '1.25rem', display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ backgroundColor: 'rgba(239,68,68,0.1)', color: '#ef4444', padding: '0.75rem', borderRadius: 'var(--radius-md)' }}>
                  <Flame size={24} />
                </div>
                <div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>STUDY STREAK</span>
                  <h3 style={{ fontSize: '1.5rem', fontWeight: 800 }}>
                    {stats?.streak_days || 0} days
                  </h3>
                </div>
              </div>
            </div>

            {/* Dashboard Headers & Search controls */}
            <div style={{ 
              display: 'flex', 
              justifyContent: 'space-between', 
              alignItems: 'center', 
              marginBottom: '2rem',
              flexWrap: 'wrap',
              gap: '1rem' 
            }}>
              <div>
                <h1 style={{ fontSize: '2rem' }}>Learning Hub</h1>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem', marginTop: '0.25rem' }}>
                  Select a blueprint or upload a PDF to synthesize a new study guide.
                </p>
              </div>
              
              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                {/* Search Input bar */}
                <div style={{ position: 'relative', width: '260px' }}>
                  <Search size={16} style={{ position: 'absolute', left: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={e => setSearchQuery(e.target.value)}
                    placeholder="Search courses..."
                    style={{
                      width: '100%',
                      padding: '0.6rem 1rem 0.6rem 2.25rem',
                      borderRadius: 'var(--radius-md)',
                      border: '1px solid var(--border-color)',
                      backgroundColor: 'rgba(255, 255, 255, 0.02)',
                      color: 'var(--text-primary)',
                      fontSize: '0.85rem'
                    }}
                  />
                </div>
                
                <button className="btn btn-primary" onClick={() => setView('generator')}>
                  <Plus size={18} /> New Course
                </button>
              </div>
            </div>

            {loadingCourses ? (
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem', padding: '5rem 0' }}>
                <div className="spinner" style={{ width: 32, height: 32 }}></div>
                <p style={{ color: 'var(--text-secondary)' }}>Loading generated courses...</p>
              </div>
            ) : filteredCourses.length === 0 ? (
              <div className="empty-state">
                <Database size={48} />
                <h3>{searchQuery ? 'No matching courses' : 'No courses found'}</h3>
                <p>
                  {searchQuery 
                    ? 'Try adjusting your keywords or search terms.' 
                    : 'Your library is empty. Upload a text PDF to automatically build your first custom course.'}
                </p>
                {!searchQuery && (
                  <button className="btn btn-primary" onClick={() => setView('generator')}>
                    <Plus size={18} /> Create a Course
                  </button>
                )}
              </div>
            ) : (
              <div className="dashboard-grid-layout" style={{ display: 'grid', gridTemplateColumns: '1fr 320px', gap: '2rem', alignItems: 'start' }}>
                <div style={{ flex: 1 }}>
                  {!searchQuery.trim() ? (
                    <div className="course-grid">
                      {filteredCourses.map((course) => (
                        <div 
                          key={course.id} 
                          className="glass-card course-card"
                          onClick={() => handleLoadCourseDetail(course.id)}
                        >
                          <div>
                            <div className="course-card-meta" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                                <Calendar size={12} />
                                <span>{formatDate(course.created_at)}</span>
                              </div>
                              <button
                                onClick={(e) => handleDeleteCourse(e, course.id, course.title)}
                                style={{
                                  background: 'none',
                                  border: 'none',
                                  color: 'var(--text-secondary)',
                                  cursor: 'pointer',
                                  padding: '4px',
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  borderRadius: '4px',
                                  transition: 'color 0.2s, background-color 0.2s'
                                }}
                                onMouseEnter={(e) => {
                                  e.currentTarget.style.color = '#ef4444';
                                  e.currentTarget.style.backgroundColor = 'rgba(239, 68, 68, 0.1)';
                                }}
                                onMouseLeave={(e) => {
                                  e.currentTarget.style.color = 'var(--text-secondary)';
                                  e.currentTarget.style.backgroundColor = 'transparent';
                                }}
                                title="Delete Course"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                            <h3>{course.title}</h3>
                            <p>{course.description || 'No description available.'}</p>
                          </div>

                          <div>
                            {/* Completion Progress Bar */}
                            <div style={{ marginBottom: '1rem' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: '0.25rem', fontWeight: 600 }}>
                                <span style={{ color: 'var(--text-secondary)' }}>Completion</span>
                                <span style={{ color: 'var(--primary)' }}>{course.percentage || 0}%</span>
                              </div>
                              <div style={{ width: '100%', height: 4, backgroundColor: 'rgba(255,255,255,0.05)', borderRadius: 2, overflow: 'hidden' }}>
                                <div style={{ 
                                  height: '100%', 
                                  backgroundColor: (course.percentage || 0) === 100 ? 'var(--success)' : 'var(--primary)', 
                                  width: `${course.percentage || 0}%`,
                                  transition: 'width 0.3s ease' 
                                }}></div>
                              </div>
                            </div>

                            <div style={{ 
                              display: 'flex', 
                              alignItems: 'center', 
                              justifyContent: 'space-between', 
                              borderTop: '1px solid var(--border-color)', 
                              paddingTop: '0.75rem'
                            }}>
                              <span style={{ fontSize: '0.85rem', color: 'var(--primary)', fontWeight: 600 }}>
                                Study Course &rarr;
                              </span>
                              {loadingDetail && currentCourse?.id === course.id && (
                                <div className="spinner" style={{ width: 14, height: 14 }}></div>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div>
                      {/* Course Matches */}
                      <h3 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--primary)' }}>
                        📘 Course Matches ({filteredCourses.length})
                      </h3>
                      {filteredCourses.length === 0 ? (
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', marginBottom: '2.5rem', fontStyle: 'italic' }}>
                          No course titles match your query.
                        </p>
                      ) : (
                        <div className="course-grid" style={{ marginBottom: '2.5rem', gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))' }}>
                          {filteredCourses.map((course) => (
                            <div 
                              key={course.id} 
                              className="glass-card course-card"
                              onClick={() => handleLoadCourseDetail(course.id)}
                            >
                              <div>
                                <div className="course-card-meta" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                                    <Calendar size={12} />
                                    <span>{formatDate(course.created_at)}</span>
                                  </div>
                                </div>
                                <h3>{course.title}</h3>
                                <p style={{ fontSize: '0.8rem', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
                                  {course.description || 'No description.'}
                                </p>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {/* Content Matches (Inside Lessons) */}
                      <h3 style={{ fontSize: '1.15rem', fontWeight: 700, marginBottom: '1.25rem', display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--primary)' }}>
                        🔍 Lesson & Content Matches ({lessonSearchResults.length})
                        {isSearchingContent && <div className="spinner" style={{ width: 14, height: 14, marginLeft: '0.5rem' }}></div>}
                      </h3>
                      {lessonSearchResults.length === 0 ? (
                        <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem', fontStyle: 'italic' }}>
                          {isSearchingContent ? 'Searching lesson texts...' : 'No matching text found inside lessons.'}
                        </p>
                      ) : (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                          {lessonSearchResults.map((match) => (
                            <div 
                              key={match.id} 
                              className="glass-card" 
                              onClick={() => handleLoadCourseDetail(match.course_id, match.id)}
                              style={{ 
                                padding: '1.25rem', 
                                cursor: 'pointer', 
                                transition: 'all 0.2s ease',
                                border: '1px solid var(--border-color)'
                              }}
                              onMouseEnter={e => {
                                e.currentTarget.style.borderColor = 'var(--primary)';
                                e.currentTarget.style.transform = 'translateY(-2px)';
                              }}
                              onMouseLeave={e => {
                                e.currentTarget.style.borderColor = 'var(--border-color)';
                                e.currentTarget.style.transform = 'translateY(0)';
                              }}
                            >
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                                <span style={{ fontSize: '0.72rem', color: 'var(--primary)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                                  {match.course_title} &bull; Module {match.module_number}
                                </span>
                                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                                  {match.module_title}
                                </span>
                              </div>
                              <h4 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: '0.5rem' }}>
                                {match.lesson_title}
                              </h4>
                              <p style={{ 
                                fontSize: '0.82rem', 
                                color: 'var(--text-secondary)', 
                                lineHeight: '1.5', 
                                fontStyle: 'italic', 
                                background: 'rgba(0,0,0,0.15)', 
                                padding: '0.75rem', 
                                borderRadius: 'var(--radius-sm)', 
                                borderLeft: '3px solid var(--primary)',
                                margin: 0
                              }}>
                                {renderSnippet(match.explanation || match.summary || '', searchQuery)}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Recent Quizzes Sidebar Panel */}
                <div className="glass-card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', gap: '1.25rem', position: 'sticky', top: '100px' }}>
                  <div>
                    <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '0.25rem' }}>Recent Performance</h3>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Your completed course quizzes</p>
                  </div>
                  
                  {stats?.quiz_attempts && stats.quiz_attempts.length > 0 ? (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                      {stats.quiz_attempts.map((attempt) => (
                        <div 
                          key={attempt.id} 
                          onClick={() => handleViewQuizAttempt(attempt)}
                          style={{ 
                            padding: '0.75rem', 
                            borderRadius: 'var(--radius-sm)', 
                            background: 'rgba(255,255,255,0.01)', 
                            border: '1px solid var(--border-color)',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '0.25rem',
                            cursor: 'pointer',
                            transition: 'transform 0.2s, border-color 0.2s'
                          }}
                          onMouseEnter={e => {
                            e.currentTarget.style.transform = 'translateY(-2px)';
                            e.currentTarget.style.borderColor = 'var(--primary)';
                          }}
                          onMouseLeave={e => {
                            e.currentTarget.style.transform = 'translateY(0)';
                            e.currentTarget.style.borderColor = 'var(--border-color)';
                          }}
                          title="Click to review quiz questions"
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', fontWeight: 600 }}>
                            <span style={{ textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap', maxWidth: '140px' }}>
                              {attempt.module_title}
                            </span>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                              <span style={{ color: (attempt.score / attempt.total_questions) >= 0.8 ? 'var(--success)' : 'var(--primary)' }}>
                                {attempt.score}/{attempt.total_questions}
                              </span>
                              <button
                                onClick={(e) => handleDeleteQuizAttempt(e, attempt.id)}
                                style={{
                                  background: 'none',
                                  border: 'none',
                                  color: 'var(--text-secondary)',
                                  cursor: 'pointer',
                                  fontSize: '0.95rem',
                                  lineHeight: 1,
                                  padding: '2px 4px',
                                  borderRadius: '4px',
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'center',
                                  transition: 'all 0.2s'
                                }}
                                onMouseEnter={(e) => {
                                  e.currentTarget.style.color = 'var(--error)';
                                  e.currentTarget.style.backgroundColor = 'rgba(239, 68, 68, 0.1)';
                                }}
                                onMouseLeave={(e) => {
                                  e.currentTarget.style.color = 'var(--text-secondary)';
                                  e.currentTarget.style.backgroundColor = 'transparent';
                                }}
                                title="Delete score history"
                              >
                                &times;
                              </button>
                            </div>
                          </div>
                          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                            {attempt.course_title}
                          </span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ 
                      padding: '2rem 1rem', 
                      borderRadius: 'var(--radius-sm)', 
                      background: 'rgba(255,255,255,0.01)', 
                      border: '1px dashed var(--border-color)',
                      textAlign: 'center',
                      color: 'var(--text-muted)',
                      fontSize: '0.8rem'
                    }}>
                      No quiz scores recorded yet. Complete module lessons to open quizzes!
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {view === 'generator' && user && (
          <CourseGenerator 
            userId={user.id}
            onCourseGenerated={handleCourseGenerated}
            onCancel={() => setView('dashboard')}
          />
        )}

        {view === 'viewer' && currentCourse && (
          <CourseViewer 
            course={currentCourse}
            userId={user.id}
            onBackToDashboard={() => {
              setView('dashboard');
              fetchCourses(user.id);
            }}
          />
        )}

        {showHistoryModal && (
          <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(5, 8, 15, 0.85)',
            backdropFilter: 'blur(8px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '1rem'
          }}>
            <div className="glass-card" style={{ maxWidth: '520px', width: '100%', padding: '2rem', border: '1px solid var(--warning)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.4rem' }}>
                  <Clock style={{ color: 'var(--warning)' }} />
                  Digital Wellbeing
                </h3>
                <button 
                  onClick={() => setShowHistoryModal(false)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--text-secondary)',
                    fontSize: '1.5rem',
                    cursor: 'pointer',
                    padding: '0.25rem'
                  }}
                >
                  &times;
                </button>
              </div>

              <div style={{ marginBottom: '1.5rem' }}>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '0.5rem' }}>
                  Your daily study time history for the last 7 days:
                </p>
                <div style={{ 
                  backgroundColor: 'rgba(245, 158, 11, 0.05)', 
                  borderLeft: '4px solid var(--warning)',
                  padding: '0.75rem 1rem',
                  borderRadius: '0 8px 8px 0',
                  marginBottom: '1.5rem'
                }}>
                  <span style={{ fontSize: '0.75rem', color: 'var(--warning)', fontWeight: 600, display: 'block', textTransform: 'uppercase' }}>Today's Total</span>
                  <h2 style={{ fontSize: '1.8rem', fontWeight: 800, margin: '0.1rem 0' }}>
                    {(() => {
                      const totalSeconds = stats?.total_study_time_seconds || 0;
                      const hrs = Math.floor(totalSeconds / 3600);
                      const mins = Math.round((totalSeconds % 3600) / 60);
                      if (hrs > 0) {
                        return `${hrs} hr${hrs > 1 ? 's' : ''} ${mins} min${mins !== 1 ? 's' : ''}`;
                      }
                      return `${mins} min${mins !== 1 ? 's' : ''}`;
                    })()}
                  </h2>
                </div>
              </div>

              {/* Bar Chart Container */}
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between', 
                alignItems: 'flex-end', 
                height: '200px', 
                padding: '1rem 0',
                borderBottom: '1px solid var(--border-color)',
                marginBottom: '1rem',
                gap: '0.5rem'
              }}>
                {(() => {
                  const history = stats?.study_history || [];
                  const maxSec = Math.max(...history.map(h => h.seconds), 60); // min max height scale of 1 min
                  
                  return history.map((day) => {
                    const mins = Math.round(day.seconds / 60);
                    const heightPercent = (day.seconds / maxSec) * 100;
                    
                    const dateObj = new Date(day.date + 'T00:00:00'); // ensure local date parsing
                    const dayLabel = dateObj.toLocaleDateString(undefined, { weekday: 'short' });
                    const dateLabel = dateObj.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
                    
                    const isToday = day.date === new Date().toISOString().split('T')[0] || 
                                    day.date === `${new Date().getFullYear()}-${String(new Date().getMonth() + 1).padStart(2, '0')}-${String(new Date().getDate()).padStart(2, '0')}`;

                    return (
                      <div key={day.date} style={{ 
                        display: 'flex', 
                        flexDirection: 'column', 
                        alignItems: 'center', 
                        flex: 1, 
                        height: '100%', 
                        justifyContent: 'flex-end'
                      }}>
                        <div style={{ 
                          fontSize: '0.65rem', 
                          fontWeight: 700, 
                          color: isToday ? 'var(--warning)' : 'var(--text-secondary)',
                          marginBottom: '0.25rem' 
                        }}>
                          {mins > 0 ? `${mins}m` : '-'}
                        </div>
                        <div style={{ 
                          height: `${Math.max(4, heightPercent * 0.75)}%`, // scale to leave room for labels
                          width: '100%', 
                          maxHeight: '120px',
                          background: isToday 
                            ? 'linear-gradient(to top, #fbbf24, #f59e0b)' 
                            : 'linear-gradient(to top, rgba(245, 158, 11, 0.3), rgba(245, 158, 11, 0.7))', 
                          borderRadius: '4px 4px 0 0',
                          transition: 'height 0.3s ease',
                          boxShadow: isToday ? '0 0 12px rgba(245, 158, 11, 0.4)' : 'none',
                          cursor: 'pointer'
                        }}
                        title={`${dateLabel}: ${mins} minutes`}
                        />
                        <div style={{ 
                          fontSize: '0.7rem', 
                          fontWeight: isToday ? 700 : 500,
                          color: isToday ? 'var(--warning)' : 'var(--text-secondary)', 
                          marginTop: '0.5rem' 
                        }}>
                          {dayLabel}
                        </div>
                        <div style={{ 
                          fontSize: '0.55rem', 
                          color: 'var(--text-muted)' 
                        }}>
                          {dateLabel}
                        </div>
                      </div>
                    );
                  });
                })()}
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
                <button 
                  className="btn btn-secondary" 
                  onClick={() => setShowHistoryModal(false)}
                  style={{ padding: '0.5rem 1.25rem', fontSize: '0.85rem' }}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}

        {showAttemptModal && selectedAttempt && (
          <div style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(5, 8, 15, 0.85)',
            backdropFilter: 'blur(8px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            padding: '1rem'
          }}>
            <div className="glass-card" style={{ maxWidth: '640px', width: '100%', padding: '2rem', maxHeight: '85vh', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.75rem' }}>
                <div>
                  <h3 style={{ fontSize: '1.3rem', color: 'var(--text-primary)' }}>Quiz Review</h3>
                  <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                    {selectedAttempt.course_title} &bull; {selectedAttempt.module_title}
                  </span>
                </div>
                <button 
                  onClick={() => setShowAttemptModal(false)}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--text-secondary)',
                    fontSize: '1.5rem',
                    cursor: 'pointer',
                    padding: '0.25rem'
                  }}
                >
                  &times;
                </button>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: 'rgba(255,255,255,0.02)', padding: '0.75rem 1rem', borderRadius: 'var(--radius-sm)' }}>
                <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                  Completed on: {formatDate(selectedAttempt.completed_at)}
                </span>
                <span style={{ 
                  fontSize: '1.05rem', 
                  fontWeight: 800,
                  color: (selectedAttempt.score / selectedAttempt.total_questions) >= 0.8 ? 'var(--success)' : 'var(--primary)'
                }}>
                  Score: {selectedAttempt.score} / {selectedAttempt.total_questions} ({Math.round(selectedAttempt.score / selectedAttempt.total_questions * 100)}%)
                </span>
              </div>

              <div style={{ overflowY: 'auto', flex: 1, paddingRight: '0.5rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                {loadingAttemptQuiz ? (
                  <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem', padding: '3rem 0' }}>
                    <div className="spinner" style={{ width: 28, height: 28 }}></div>
                    <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Loading quiz questions...</span>
                  </div>
                ) : attemptQuestions.length === 0 ? (
                  <p style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.88rem', fontStyle: 'italic', padding: '2rem 0' }}>
                    No quiz questions recorded for this module.
                  </p>
                ) : (
                  attemptQuestions.map((q, idx) => (
                    <div key={q.id} style={{ 
                      padding: '1rem', 
                      borderRadius: 'var(--radius-md)', 
                      background: 'rgba(255,255,255,0.02)', 
                      border: '1px solid var(--border-color)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '0.75rem'
                    }}>
                      <h4 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                        {idx + 1}. {q.question_text}
                      </h4>
                      {q.options && q.options.length > 0 && (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', paddingLeft: '0.5rem' }}>
                          {q.options.map((opt: string) => {
                            const isCorrect = opt === q.correct_answer;
                            return (
                              <div 
                                key={opt} 
                                style={{ 
                                  padding: '0.5rem 0.75rem', 
                                  borderRadius: 'var(--radius-sm)', 
                                  fontSize: '0.85rem',
                                  border: isCorrect ? '1px solid var(--success)' : '1px solid var(--border-color)',
                                  backgroundColor: isCorrect ? 'rgba(16, 185, 129, 0.05)' : 'transparent',
                                  color: isCorrect ? 'var(--success)' : 'var(--text-secondary)',
                                  fontWeight: isCorrect ? 600 : 400,
                                  display: 'flex',
                                  alignItems: 'center',
                                  justifyContent: 'space-between'
                                }}
                              >
                                <span>{opt}</span>
                                {isCorrect && (
                                  <span style={{ fontSize: '0.7rem', backgroundColor: 'var(--success)', color: '#fff', padding: '0.1rem 0.4rem', borderRadius: '4px', textTransform: 'uppercase', fontWeight: 700 }}>
                                    Correct
                                  </span>
                                )}
                              </div>
                            );
                          })}
                        </div>
                      )}
                      {q.question_type === 'true_false' && (
                        <div style={{ display: 'flex', gap: '0.5rem', paddingLeft: '0.5rem' }}>
                          {['True', 'False'].map((opt) => {
                            const isCorrect = opt.toLowerCase() === q.correct_answer.toLowerCase();
                            return (
                              <div 
                                key={opt} 
                                style={{ 
                                  padding: '0.4rem 0.75rem', 
                                  borderRadius: 'var(--radius-sm)', 
                                  fontSize: '0.85rem',
                                  border: isCorrect ? '1px solid var(--success)' : '1px solid var(--border-color)',
                                  backgroundColor: isCorrect ? 'rgba(16, 185, 129, 0.05)' : 'transparent',
                                  color: isCorrect ? 'var(--success)' : 'var(--text-secondary)',
                                  fontWeight: isCorrect ? 600 : 400
                                }}
                              >
                                {opt} {isCorrect && '✓'}
                              </div>
                            );
                          })}
                        </div>
                      )}
                      {q.question_type === 'short_answer' && (
                        <div style={{ paddingLeft: '0.5rem', fontSize: '0.85rem' }}>
                          <span style={{ color: 'var(--text-muted)' }}>Correct Answer: </span>
                          <strong style={{ color: 'var(--success)' }}>{q.correct_answer}</strong>
                        </div>
                      )}
                      <div style={{ 
                        padding: '0.75rem', 
                        borderRadius: 'var(--radius-sm)', 
                        background: 'rgba(59,130,246,0.03)', 
                        borderLeft: '3px solid var(--primary)', 
                        fontSize: '0.8rem',
                        color: 'var(--text-secondary)',
                        lineHeight: '1.4'
                      }}>
                        <strong style={{ color: 'var(--primary)', display: 'block', marginBottom: '0.2rem' }}>Explanation:</strong>
                        {q.explanation}
                      </div>
                    </div>
                  ))
                )}
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', borderTop: '1px solid var(--border-color)', paddingTop: '0.75rem' }}>
                <button 
                  className="btn btn-secondary" 
                  onClick={() => setShowAttemptModal(false)}
                  style={{ padding: '0.5rem 1.25rem', fontSize: '0.85rem' }}
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
        </ErrorBoundary>
      </main>
    </div>
  );
}

export default App;
