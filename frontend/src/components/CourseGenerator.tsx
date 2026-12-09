import React, { useState, useRef } from 'react';
import { Upload, AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import { API_BASE_URL } from '../config';

interface CourseGeneratorProps {
  userId?: string;
  onCourseGenerated: (courseId: string) => void;
  onCancel: () => void;
}

export const CourseGenerator: React.FC<CourseGeneratorProps> = ({ userId, onCourseGenerated, onCancel }) => {
  const [file, setFile] = useState<File | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [currentStep, setCurrentStep] = useState(1);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(true);
  };

  const handleDragLeave = () => {
    setDragging(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      const droppedFile = e.dataTransfer.files[0];
      if (droppedFile.type === 'application/pdf') {
        setFile(droppedFile);
        setError(null);
      } else {
        setError('Only PDF files are supported.');
      }
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
      setError(null);
    }
  };

  const startGeneration = async () => {
    if (!file) return;

    setIsGenerating(true);
    setCurrentStep(1);
    setError(null);

    // Simulate Step 1 (Parsing text from PDF) for a few seconds
    const step1Timer = setTimeout(() => {
      setCurrentStep(2);
    }, 3000);

    const formData = new FormData();
    formData.append('file', file);

    try {
      // Execute the request to FastAPI
      const url = userId 
        ? `${API_BASE_URL}/api/courses/generate?user_id=${encodeURIComponent(userId)}`
        : `${API_BASE_URL}/api/courses/generate`;
      const response = await fetch(url, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to generate course.');
      }

      const result = await response.json();
      
      // Clear step 1 timer in case it hasn't fired yet
      clearTimeout(step1Timer);
      
      // Complete Step 2 and transition to Step 3 (Saving to DB)
      setCurrentStep(3);
      
      // Quick buffer to show saving step
      setTimeout(() => {
        setIsGenerating(false);
        onCourseGenerated(result.course_id);
      }, 1500);

    } catch (err: any) {
      clearTimeout(step1Timer);
      setIsGenerating(false);
      setError(err.message || 'An error occurred during course generation.');
    }
  };

  return (
    <div className="generator-container">
      <div className="glass-card">
        <h2 style={{ fontSize: '1.75rem', marginBottom: '0.75rem' }}>Convert PDF to E-Course</h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '2.5rem', fontSize: '0.95rem' }}>
          Upload any text-based study guide, research paper, or textbook chapter in PDF format. 
          Our AI client will extract key content, generate modules with structured lessons, and compose interactive quizzes.
        </p>

        {!isGenerating ? (
          <div>
            {error && (
              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '1rem',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--error-bg)',
                border: '1px solid var(--error-border)',
                color: 'var(--error)',
                marginBottom: '1.5rem',
                textAlign: 'left'
              }}>
                <AlertCircle size={20} />
                <span style={{ fontSize: '0.9rem', fontWeight: 500 }}>{error}</span>
              </div>
            )}

            {!file ? (
              <div 
                className={`upload-zone ${dragging ? 'dragging' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
              >
                <Upload size={48} />
                <div className="upload-zone-text">
                  <h3>Drag and drop your PDF here</h3>
                  <p>or click to browse your files</p>
                </div>
                <input 
                  type="file" 
                  ref={fileInputRef} 
                  onChange={handleFileSelect} 
                  accept=".pdf" 
                  style={{ display: 'none' }} 
                />
              </div>
            ) : (
              <div style={{ 
                padding: '1.5rem', 
                borderRadius: 'var(--radius-md)', 
                border: '1px solid var(--border-color)', 
                background: 'rgba(255,255,255,0.01)',
                display: 'flex', 
                flexDirection: 'column', 
                gap: '1rem' 
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div style={{ textAlign: 'left' }}>
                    <p style={{ fontWeight: 600, fontSize: '1rem' }}>{file.name}</p>
                    <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                      {(file.size / (1024 * 1024)).toFixed(2)} MB &bull; PDF Document
                    </p>
                  </div>
                  <button 
                    className="btn btn-secondary" 
                    onClick={() => setFile(null)}
                    style={{ padding: '0.4rem 0.8rem', fontSize: '0.85rem' }}
                  >
                    Remove
                  </button>
                </div>

                <div style={{ display: 'flex', gap: '1rem', marginTop: '1rem' }}>
                  <button className="btn btn-secondary" style={{ flex: 1 }} onClick={onCancel}>
                    Cancel
                  </button>
                  <button className="btn btn-primary" style={{ flex: 2 }} onClick={startGeneration}>
                    Generate Course
                  </button>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div style={{ padding: '1rem 0' }}>
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '1rem', marginBottom: '2rem' }}>
              <Loader2 className="spinner" size={32} style={{ color: 'var(--primary)' }} />
              <h3 style={{ fontSize: '1.25rem' }}>Synthesizing Course Materials</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                Please keep this tab open. This process usually takes 15-30 seconds.
              </p>
            </div>

            <div className="loading-steps-container">
              <div className={`loading-step ${currentStep === 1 ? 'active' : ''} ${currentStep > 1 ? 'completed' : ''}`}>
                <div className="loading-step-status">
                  {currentStep > 1 ? (
                    <CheckCircle2 size={18} style={{ color: 'var(--success)' }} />
                  ) : currentStep === 1 ? (
                    <Loader2 className="spinner" size={16} />
                  ) : (
                    <div style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'var(--text-muted)' }}></div>
                  )}
                </div>
                <div>
                  <p style={{ fontSize: '0.95rem', fontWeight: 600 }}>Extracting PDF Context</p>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Reading text blocks and validating characters</p>
                </div>
              </div>

              <div className={`loading-step ${currentStep === 2 ? 'active' : ''} ${currentStep > 2 ? 'completed' : ''}`}>
                <div className="loading-step-status">
                  {currentStep > 2 ? (
                    <CheckCircle2 size={18} style={{ color: 'var(--success)' }} />
                  ) : currentStep === 2 ? (
                    <Loader2 className="spinner" size={16} />
                  ) : (
                    <div style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'var(--text-muted)' }}></div>
                  )}
                </div>
                <div>
                  <p style={{ fontSize: '0.95rem', fontWeight: 600 }}>Structuring Syllabus & Content</p>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Generating modules, lesson guides, and quiz answers</p>
                </div>
              </div>

              <div className={`loading-step ${currentStep === 3 ? 'active' : ''} ${currentStep > 3 ? 'completed' : ''}`}>
                <div className="loading-step-status">
                  {currentStep > 3 ? (
                    <CheckCircle2 size={18} style={{ color: 'var(--success)' }} />
                  ) : currentStep === 3 ? (
                    <Loader2 className="spinner" size={16} />
                  ) : (
                    <div style={{ width: 8, height: 8, borderRadius: '50%', backgroundColor: 'var(--text-muted)' }}></div>
                  )}
                </div>
                <div>
                  <p style={{ fontSize: '0.95rem', fontWeight: 600 }}>Saving to Database Storage</p>
                  <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Committing relational data package to Supabase</p>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
