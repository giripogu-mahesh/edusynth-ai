import React, { useState, useEffect } from 'react';
import type { CourseBlueprint, Lesson, Module } from '../types';
import { QuizModule } from './QuizModule';
import { Chatbot } from './Chatbot';
import { API_BASE_URL } from '../config';
import { BookOpen, HelpCircle, CheckCircle2, ChevronRight, MessageSquare, CheckSquare, Square, Loader2 } from 'lucide-react';

interface CourseViewerProps {
  course: CourseBlueprint;
  onBackToDashboard: () => void;
  userId: string;
}

type SelectedItem = 
  | { type: 'intro' }
  | { type: 'lesson'; moduleIdx: number; lessonIdx: number }
  | { type: 'quiz'; moduleIdx: number; module: Module };

const formatLessonContent = (text: string, scale: number = 1.0) => {
  if (!text) return null;
  
  const lines = text.split('\n');
  const elements: React.ReactNode[] = [];
  
  let currentListItems: string[] = [];
  let currentParagraphLines: string[] = [];
  
  const flushParagraph = (key: string | number) => {
    if (currentParagraphLines.length > 0) {
      const paragraphText = currentParagraphLines.join('\n').trim();
      currentParagraphLines = [];
      if (paragraphText) {
        const parts = paragraphText.split(/(\*\*.*?\*\*)/g);
        const content = parts.map((part, i) => {
          if (part.startsWith('**') && part.endsWith('**')) {
            return <strong key={i} style={{ color: 'var(--text-primary)' }}>{part.slice(2, -2)}</strong>;
          }
          return part;
        });
        elements.push(
          <p 
            key={`p-${key}`} 
            style={{ 
              marginBottom: '1.25rem', 
              lineHeight: '1.6', 
              color: '#d1d5db',
              fontWeight: 400,
              fontSize: `${1.0 * scale}rem`
            }}
          >
            {content}
          </p>
        );
      }
    }
  };
  
  const flushList = (key: string | number) => {
    if (currentListItems.length > 0) {
      const items = [...currentListItems];
      currentListItems = [];
      elements.push(
        <ul 
          key={`ul-${key}`} 
          style={{ 
            paddingLeft: '1.5rem', 
            marginBottom: '1.25rem', 
            listStyleType: 'disc',
            display: 'flex',
            flexDirection: 'column',
            gap: '0.5rem'
          }}
        >
          {items.map((item, i) => (
            <li key={i} style={{ color: '#d1d5db', fontWeight: 400, lineHeight: '1.6', fontSize: `${1.0 * scale}rem` }}>
              {item.split(/(\*\*.*?\*\*)/g).map((part, pi) => {
                if (part.startsWith('**') && part.endsWith('**')) {
                  return <strong key={pi} style={{ color: 'var(--text-primary)' }}>{part.slice(2, -2)}</strong>;
                }
                return part;
              })}
            </li>
          ))}
        </ul>
      );
    }
  };

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.trim();
    
    if (!trimmed) {
      flushList(i);
      flushParagraph(i);
      continue;
    }
    
    // Check if it's a heading
    if (trimmed.startsWith('## ') || trimmed.startsWith('### ')) {
      flushList(i);
      flushParagraph(i);
      
      if (trimmed.startsWith('### ')) {
        elements.push(
          <h4 
            key={`h4-${i}`} 
            style={{ 
              fontSize: `${1.15 * scale}rem`, 
              color: 'var(--text-primary)', 
              marginTop: `${1.5 * scale}rem`, 
              marginBottom: '0.5rem', 
              fontWeight: 700 
            }}
          >
            {trimmed.replace('### ', '')}
          </h4>
        );
      } else {
        elements.push(
          <h3 
            key={`h3-${i}`} 
            style={{ 
              fontSize: `${1.4 * scale}rem`, 
              color: 'var(--text-primary)', 
              marginTop: `${2.0 * scale}rem`, 
              marginBottom: '0.85rem', 
              fontWeight: 700,
              borderBottom: '1px solid var(--border-color)',
              paddingBottom: '0.35rem'
            }}
          >
            {trimmed.replace('## ', '')}
          </h3>
        );
      }
      continue;
    }
    
    // Check if it's a list item
    if (trimmed.startsWith('- ') || trimmed.startsWith('* ')) {
      flushParagraph(i);
      const cleanedItem = trimmed.replace(/^[-*]\s+/, '').trim();
      currentListItems.push(cleanedItem);
      continue;
    }
    
    // Otherwise, it's a paragraph line
    flushList(i);
    currentParagraphLines.push(line);
  }
  
  flushList('end');
  flushParagraph('end');
  
  return elements;
};

export const CourseViewer: React.FC<CourseViewerProps> = ({ course, onBackToDashboard, userId }) => {
  const [localCourse, setLocalCourse] = useState<CourseBlueprint>(course);
  const [selected, setSelected] = useState<SelectedItem>({ type: 'intro' });
  const [completedLessons, setCompletedLessons] = useState<string[]>([]);
  const [percentage, setPercentage] = useState(0);
  const [showChat, setShowChat] = useState(true);
  const [expandingLessonId, setExpandingLessonId] = useState<string | null>(null);
  const [readingScale, setReadingScale] = useState<number>(1.0);

  const currentLesson = selected.type === 'lesson' 
    ? localCourse.modules[selected.moduleIdx].lessons[selected.lessonIdx] 
    : null;

  useEffect(() => {
    setLocalCourse(course);
    
    if (course.initial_lesson_id) {
      for (let mIdx = 0; mIdx < course.modules.length; mIdx++) {
        const mod = course.modules[mIdx];
        for (let lIdx = 0; lIdx < mod.lessons.length; lIdx++) {
          if (mod.lessons[lIdx].id === course.initial_lesson_id) {
            setSelected({ type: 'lesson', moduleIdx: mIdx, lessonIdx: lIdx });
            return;
          }
        }
      }
    } else {
      setSelected({ type: 'intro' });
    }
  }, [course]);

  useEffect(() => {
    if (selected.type !== 'lesson') return;
    
    const lesson = localCourse.modules[selected.moduleIdx].lessons[selected.lessonIdx];
    if (!lesson || !lesson.id) return;
    
    const explanationText = lesson.explanation || lesson.content_summary || '';
    const isExpanded = explanationText.includes('##') || explanationText.includes('###');
    if (isExpanded) return;
    
    const expandLesson = async () => {
      setExpandingLessonId(lesson.id!);
      try {
        const response = await fetch(`${API_BASE_URL}/api/courses/lessons/${lesson.id}/expand`, {
          method: 'POST'
        });
        if (response.ok) {
          const updatedLesson = await response.json();
          setLocalCourse(prev => {
            const newCourse = { ...prev };
            newCourse.modules[selected.moduleIdx].lessons[selected.lessonIdx] = {
              ...newCourse.modules[selected.moduleIdx].lessons[selected.lessonIdx],
              explanation: updatedLesson.explanation,
              important_notes: updatedLesson.important_notes,
              real_world_examples: updatedLesson.real_world_examples,
              summary: updatedLesson.summary,
              key_takeaways: updatedLesson.key_takeaways
            };
            return newCourse;
          });
        }
      } catch (err) {
        console.error('Failed to expand lesson:', err);
      } finally {
        setExpandingLessonId(null);
      }
    };
    
    expandLesson();
  }, [selected, localCourse.id]);

  // Fetch student progress status from FastAPI
  const fetchProgress = async () => {
    if (!localCourse.id || !userId) return;
    try {
      const response = await fetch(`${API_BASE_URL}/api/courses/${localCourse.id}/progress/${userId}`);
      if (response.ok) {
        const data = await response.json();
        setCompletedLessons(data.completed_lessons || []);
        setPercentage(data.percentage || 0);
      }
    } catch (err) {
      console.error('Failed to load course progress:', err);
    }
  };

  useEffect(() => {
    fetchProgress();
  }, [localCourse.id, userId]);

  // Periodic heartbeat to track study time spent on the active lesson
  useEffect(() => {
    if (selected.type !== 'lesson' || !currentLesson || !currentLesson.id || !userId) {
      return;
    }

    const intervalTimeSeconds = 30;
    const timer = setInterval(async () => {
      try {
        const d = new Date();
        const localDate = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
        await fetch(`${API_BASE_URL}/api/progress/time`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            user_id: userId,
            lesson_id: currentLesson.id,
            seconds: intervalTimeSeconds,
            local_date: localDate
          })
        });
      } catch (err) {
        console.error('Failed to log study heartbeat:', err);
      }
    }, intervalTimeSeconds * 1000);

    return () => clearInterval(timer);
  }, [selected, currentLesson?.id, userId]);

  // Mark lesson as complete / incomplete
  const handleToggleProgress = async (lessonId: string, currentStatus: boolean) => {
    if (!userId) return;
    try {
      const response = await fetch(`${API_BASE_URL}/api/progress/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          lesson_id: lessonId,
          completed: !currentStatus
        })
      });
      if (response.ok) {
        fetchProgress();
      }
    } catch (err) {
      console.error('Failed to toggle progress:', err);
    }
  };

  const handleSelectLesson = (moduleIdx: number, lessonIdx: number, _lesson?: Lesson) => {
    setSelected({ type: 'lesson', moduleIdx, lessonIdx });
  };

  const handleSelectQuiz = (moduleIdx: number, module: Module) => {
    setSelected({ type: 'quiz', moduleIdx, module });
  };



  return (
    <div>
      {/* Top bar control links */}
      <div style={{ 
        marginBottom: '1.5rem', 
        display: 'flex', 
        justifyContent: 'space-between', 
        alignItems: 'center', 
        flexWrap: 'wrap', 
        gap: '1rem' 
      }}>
        <button className="btn btn-secondary" onClick={onBackToDashboard}>
          &larr; Back to Courses
        </button>
        <button 
          className="btn" 
          onClick={() => setShowChat(!showChat)}
          style={{
            backgroundColor: showChat ? 'var(--primary-glow)' : 'rgba(255,255,255,0.03)',
            borderColor: showChat ? 'var(--primary)' : 'var(--border-color)',
            borderStyle: 'solid',
            borderWidth: '1px',
            color: showChat ? 'var(--text-primary)' : 'var(--text-secondary)'
          }}
        >
          <MessageSquare size={16} /> {showChat ? 'Hide AI Companion' : 'Show AI Companion'}
        </button>
      </div>

      {/* Split layout - Sidebar | Content Pane | Companion Chat */}
      <div 
        className="viewer-layout" 
        style={{ 
          gridTemplateColumns: showChat ? '260px 1fr 340px' : '280px 1fr',
          transition: 'grid-template-columns 0.3s ease'
        }}
      >
        {/* Sidebar Nav */}
        <aside className="viewer-sidebar">
          {/* Progress gauge widget */}
          <div style={{ 
            marginBottom: '1.5rem', 
            padding: '1rem', 
            background: 'rgba(255,255,255,0.02)', 
            borderRadius: 'var(--radius-md)', 
            border: '1px solid var(--border-color)' 
          }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
              YOUR PROGRESS
            </span>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: '0.25rem' }}>
              <span style={{ fontWeight: 800, fontSize: '1.25rem', color: 'var(--primary)' }}>{percentage}%</span>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                {completedLessons.length} lessons done
              </span>
            </div>
            <div style={{ 
              width: '100%', 
              height: 6, 
              background: 'rgba(255,255,255,0.05)', 
              borderRadius: 3, 
              overflow: 'hidden', 
              marginTop: '0.5rem' 
            }}>
              <div style={{ 
                height: '100%', 
                background: 'linear-gradient(90deg, var(--primary), #8b5cf6)', 
                width: `${percentage}%`, 
                transition: 'width 0.3s ease' 
              }}></div>
            </div>
          </div>

          <div 
            className={`sidebar-item ${selected.type === 'intro' ? 'active' : ''}`}
            onClick={() => setSelected({ type: 'intro' })}
            style={{ fontWeight: 'bold', marginBottom: '1.5rem' }}
          >
            <BookOpen size={18} /> Course Overview
          </div>

          {localCourse.modules.map((mod, modIdx) => (
            <div key={modIdx} className="module-group">
              <div className="module-header">
                Module {mod.module_number}: {mod.module_title}
              </div>
              
              {mod.lessons.map((lesson, lesIdx) => {
                const isActive = selected.type === 'lesson' && 
                                 selected.moduleIdx === modIdx && 
                                 selected.lessonIdx === lesIdx;
                const isCompleted = lesson.id ? completedLessons.includes(lesson.id) : false;
                
                return (
                  <div
                    key={lesIdx}
                    className={`sidebar-item ${isActive ? 'active' : ''}`}
                    onClick={() => handleSelectLesson(modIdx, lesIdx, lesson)}
                    style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem' }}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', overflow: 'hidden', flex: 1 }}>
                      <BookOpen size={14} style={{ flexShrink: 0 }} />
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {lesson.lesson_title}
                      </span>
                    </div>
                    {isCompleted && (
                      <CheckCircle2 size={12} style={{ color: 'var(--success)', flexShrink: 0 }} />
                    )}
                  </div>
                );
              })}

              {mod.quiz && mod.quiz.questions && mod.quiz.questions.length > 0 && (
                <div
                  className={`sidebar-item ${selected.type === 'quiz' && selected.moduleIdx === modIdx ? 'active' : ''}`}
                  onClick={() => handleSelectQuiz(modIdx, mod)}
                >
                  <HelpCircle size={16} />
                  <span>Module Quiz</span>
                </div>
              )}
            </div>
          ))}
        </aside>

        {/* Content Pane */}
        <main className="viewer-content">
          {selected.type === 'intro' && (
            <div className="glass-card">
              <span style={{ fontSize: '0.85rem', color: 'var(--primary)', fontWeight: 700, textTransform: 'uppercase' }}>
                Course Blueprint
              </span>
              <h1 style={{ fontSize: '2.25rem', marginTop: '0.5rem', marginBottom: '1rem', lineHeight: 1.2 }}>
                {localCourse.course_title}
              </h1>
              <p style={{ color: 'var(--text-secondary)', fontSize: '1.05rem', lineHeight: 1.6, marginBottom: '1.5rem' }}>
                {localCourse.description}
              </p>

              {/* Course Metadata Badges */}
              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '2.5rem' }}>
                {localCourse.difficulty_level && (
                  <div style={{
                    backgroundColor: 'rgba(59, 130, 246, 0.08)',
                    border: '1px solid rgba(59, 130, 246, 0.2)',
                    color: '#60a5fa',
                    padding: '0.35rem 0.75rem',
                    borderRadius: '20px',
                    fontSize: '0.78rem',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em'
                  }}>
                    Difficulty: {localCourse.difficulty_level}
                  </div>
                )}
                {localCourse.estimated_learning_time && (
                  <div style={{
                    backgroundColor: 'rgba(16, 185, 129, 0.08)',
                    border: '1px solid rgba(16, 185, 129, 0.2)',
                    color: '#34d399',
                    padding: '0.35rem 0.75rem',
                    borderRadius: '20px',
                    fontSize: '0.78rem',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em'
                  }}>
                    Time: {localCourse.estimated_learning_time}
                  </div>
                )}
                {localCourse.prerequisites && localCourse.prerequisites.length > 0 && (
                  <div style={{
                    backgroundColor: 'rgba(245, 158, 11, 0.08)',
                    border: '1px solid rgba(245, 158, 11, 0.2)',
                    color: '#fbbf24',
                    padding: '0.35rem 0.75rem',
                    borderRadius: '20px',
                    fontSize: '0.78rem',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em'
                  }}>
                    Prerequisites: {localCourse.prerequisites.join(', ')}
                  </div>
                )}
              </div>

              <h2 style={{ fontSize: '1.4rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem', marginBottom: '1.25rem' }}>
                What You Will Learn
              </h2>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                {localCourse.modules.map((mod, idx) => (
                  <div key={idx} style={{ paddingLeft: '1rem', borderLeft: '3px solid var(--primary)' }}>
                    <h3 style={{ fontSize: '1.1rem', marginBottom: '0.5rem' }}>
                      Module {mod.module_number}: {mod.module_title}
                    </h3>
                    <ul style={{ listStyleType: 'none', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                      {mod.objectives.map((obj, oIdx) => (
                        <li key={oIdx} style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                          <ChevronRight size={14} style={{ color: 'var(--primary)' }} /> {obj}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}

          {selected.type === 'lesson' && currentLesson && (
            <div className="glass-card lesson-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', gap: '1rem', flexWrap: 'wrap' }}>
                <span style={{ fontSize: '0.85rem', color: 'var(--primary)', fontWeight: 700, textTransform: 'uppercase' }}>
                  Module {selected.moduleIdx + 1} &bull; Lesson {selected.lessonIdx + 1}
                </span>
                
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                  {/* Font Size Adjuster Controls */}
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    background: 'rgba(255, 255, 255, 0.03)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 'var(--radius-md)',
                    padding: '2px 4px'
                  }}>
                    <button 
                      className="btn-text" 
                      onClick={() => setReadingScale(prev => Math.max(0.75, prev - 0.05))}
                      style={{ padding: '0.2rem 0.4rem', cursor: 'pointer', background: 'none', border: 'none', color: 'var(--text-secondary)', fontSize: '0.75rem', fontWeight: 'bold' }}
                      title="Decrease text size"
                    >
                      A-
                    </button>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', minWidth: '35px', textAlign: 'center', userSelect: 'none' }}>
                      {Math.round(readingScale * 100)}%
                    </span>
                    <button 
                      className="btn-text" 
                      onClick={() => setReadingScale(prev => Math.min(1.35, prev + 0.05))}
                      style={{ padding: '0.2rem 0.4rem', cursor: 'pointer', background: 'none', border: 'none', color: 'var(--text-secondary)', fontSize: '0.9rem', fontWeight: 'bold' }}
                      title="Increase text size"
                    >
                      A+
                    </button>
                  </div>

                  <button
                    className="btn"
                    onClick={() => currentLesson.id && handleToggleProgress(currentLesson.id, completedLessons.includes(currentLesson.id))}
                    style={{
                      backgroundColor: completedLessons.includes(currentLesson.id || '') ? 'var(--success-bg)' : 'rgba(255,255,255,0.02)',
                      borderColor: completedLessons.includes(currentLesson.id || '') ? 'var(--success)' : 'var(--border-color)',
                      borderStyle: 'solid',
                      borderWidth: '1px',
                      color: completedLessons.includes(currentLesson.id || '') ? 'var(--success)' : 'var(--text-secondary)',
                      padding: '0.4rem 0.8rem',
                      fontSize: '0.8rem'
                    }}
                  >
                    {completedLessons.includes(currentLesson.id || '') ? (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        <CheckSquare size={14} /> Completed
                      </div>
                    ) : (
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                        <Square size={14} /> Mark Complete
                      </div>
                    )}
                  </button>
                </div>
              </div>
              
              <h2 style={{ fontSize: `${1.8 * readingScale}rem`, marginBottom: '1rem' }}>{currentLesson.lesson_title}</h2>
              
              {expandingLessonId === currentLesson.id ? (
                <div style={{ padding: '4rem 0', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem' }}>
                  <Loader2 className="spinner" size={32} style={{ color: 'var(--primary)' }} />
                  <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                    AI is expanding this lesson into a detailed study guide...
                  </p>
                </div>
              ) : (
        <>
                  <div className="lesson-summary" style={{ marginTop: '1.5rem', fontSize: `${1.0 * readingScale}rem` }}>
                    {formatLessonContent(currentLesson.explanation || currentLesson.content_summary || '', readingScale)}
                  </div>

                  {/* IMPORTANT NOTES SECTION */}
                  {currentLesson.important_notes && currentLesson.important_notes.length > 0 && (
                    <div style={{
                      marginTop: '1.5rem',
                      padding: '1rem 1.25rem',
                      backgroundColor: 'rgba(239, 68, 68, 0.03)',
                      borderLeft: '4px solid #f87171',
                      borderRadius: '4px',
                      fontSize: `${0.95 * readingScale}rem`,
                      color: 'var(--text-secondary)'
                    }}>
                      <h5 style={{ fontWeight: 700, color: '#f87171', marginBottom: '0.5rem', textTransform: 'uppercase', fontSize: `${0.8 * readingScale}rem`, letterSpacing: '0.05em' }}>
                        ⚠️ Important Notes
                      </h5>
                      <ul style={{ listStyleType: 'disc', paddingLeft: '1.2rem', display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
                        {currentLesson.important_notes.map((note, idx) => (
                          <li key={idx} style={{ lineHeight: '1.5' }}>{note}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* REAL WORLD EXAMPLES SECTION */}
                  {currentLesson.real_world_examples && currentLesson.real_world_examples.length > 0 && (
                    <div style={{
                      marginTop: '1.5rem',
                      padding: '1.25rem',
                      backgroundColor: 'rgba(245, 158, 11, 0.02)',
                      border: '1px solid rgba(245, 158, 11, 0.12)',
                      borderRadius: 'var(--radius-md)',
                      fontSize: `${0.95 * readingScale}rem`,
                      color: 'var(--text-secondary)'
                    }}>
                      <h5 style={{ fontWeight: 700, color: '#fbbf24', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: `${0.82 * readingScale}rem`, textTransform: 'uppercase', letterSpacing: '0.05em' }}>
                        💡 Real-World Application
                      </h5>
                      <ul style={{ listStyleType: 'none', paddingLeft: 0, display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
                        {currentLesson.real_world_examples.map((ex, idx) => (
                          <li key={idx} style={{ lineHeight: '1.5', paddingLeft: '1.25rem', position: 'relative' }}>
                            <span style={{ position: 'absolute', left: 0, color: '#fbbf24' }}>&bull;</span>
                            {ex}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* LESSON SUMMARY SECTION */}
                  {currentLesson.summary && (
                    <div style={{
                      marginTop: '1.5rem',
                      padding: '1.25rem',
                      backgroundColor: 'rgba(255, 255, 255, 0.01)',
                      borderRadius: 'var(--radius-md)',
                      border: '1px dashed var(--border-color)',
                      fontSize: `${0.95 * readingScale}rem`,
                      lineHeight: '1.6',
                      fontStyle: 'italic',
                      color: 'var(--text-secondary)'
                    }}>
                      <strong>Recap Summary:</strong> {currentLesson.summary}
                    </div>
                  )}
 
                  {currentLesson.key_takeaways && currentLesson.key_takeaways.length > 0 && (
                    <div className="takeaways-section" style={{ borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem', marginTop: '2rem' }}>
                      <h4 style={{ fontSize: `${1.2 * readingScale}rem`, color: 'var(--primary)', marginBottom: '1rem', fontWeight: 700 }}>Key Takeaways</h4>
                      <ul className="takeaways-list" style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', listStyle: 'none', paddingLeft: 0 }}>
                        {currentLesson.key_takeaways.map((takeaway, idx) => (
                          <li key={idx} style={{ display: 'flex', gap: '0.75rem', fontSize: `${1.0 * readingScale}rem`, lineHeight: '1.5', color: 'var(--text-secondary)' }}>
                            <CheckCircle2 size={16 * readingScale} style={{ flexShrink: 0, marginTop: '0.15rem', color: 'var(--success)' }} />
                            <span>{takeaway}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {selected.type === 'quiz' && (
            <QuizModule
              questions={selected.module.quiz.questions}
              moduleTitle={`Module ${selected.module.module_number}: ${selected.module.module_title}`}
              userId={userId}
              moduleId={selected.module.id || ''}
              onClose={() => setSelected({ type: 'intro' })}
            />
          )}
        </main>

        {/* AI chat companion column */}
        {showChat && (
          <div style={{ height: '100%' }}>
            <Chatbot courseId={localCourse.id || ''} userId={userId} />
          </div>
        )}
      </div>
    </div>
  );
};
