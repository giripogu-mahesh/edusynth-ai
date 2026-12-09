import React, { useState } from 'react';
import type { QuizQuestion } from '../types';
import { CheckCircle2, XCircle, ArrowRight, RotateCcw } from 'lucide-react';
import { API_BASE_URL } from '../config';

interface QuizModuleProps {
  questions: QuizQuestion[];
  moduleTitle: string;
  onClose?: () => void;
  userId: string;
  moduleId: string;
}

export const QuizModule: React.FC<QuizModuleProps> = ({ questions, moduleTitle, onClose, userId, moduleId }) => {
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [score, setScore] = useState(0);
  const [showResults, setShowResults] = useState(false);
  
  // Keep track of answers for the results screen
  const [userAnswers, setUserAnswers] = useState<{ questionIdx: number; selected: string; correct: boolean }[]>([]);

  if (!questions || questions.length === 0) {
    return (
      <div className="glass-card">
        <h3>No quiz questions available for this module.</h3>
        {onClose && <button className="btn btn-secondary mt-4" onClick={onClose}>Back to Lessons</button>}
      </div>
    );
  }

  const currentQuestion = questions[currentIdx];

  const handleOptionSelect = (option: string) => {
    if (isSubmitted) return;
    setSelectedOption(option);
  };

  const handleSubmit = () => {
    if (!selectedOption || isSubmitted) return;
    
    let isCorrect = false;
    if (currentQuestion.question_type === 'short_answer') {
      const userVal = (selectedOption || '').trim().toLowerCase();
      const correctVal = currentQuestion.correct_answer.trim().toLowerCase();
      isCorrect = userVal === correctVal || 
                  userVal.includes(correctVal) || 
                  correctVal.includes(userVal);
    } else {
      isCorrect = selectedOption === currentQuestion.correct_answer;
    }
    
    if (isCorrect) {
      setScore(prev => prev + 1);
    }
    
    setUserAnswers(prev => [
      ...prev,
      {
        questionIdx: currentIdx,
        selected: selectedOption,
        correct: isCorrect
      }
    ]);
    
    setIsSubmitted(true);
  };

  const handleNext = () => {
    setSelectedOption(null);
    setIsSubmitted(false);
    
    if (currentIdx < questions.length - 1) {
      setCurrentIdx(prev => prev + 1);
    } else {
      setShowResults(true);
      
      // Calculate final score dynamically from answers list to prevent async state race conditions
      const finalAnswers = [
        ...userAnswers
      ];
      const finalScore = finalAnswers.reduce((acc, curr) => acc + (curr.correct ? 1 : 0), 0);
      
      // Save result score to backend
      fetch(`${API_BASE_URL}/api/quizzes/attempts`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          module_id: moduleId,
          score: finalScore,
          total_questions: questions.length
        })
      })
      .then(res => res.json())
      .then(data => console.log('Quiz score saved:', data))
      .catch(err => console.error('Failed to log attempt:', err));
    }
  };

  const handleRestart = () => {
    setCurrentIdx(0);
    setSelectedOption(null);
    setIsSubmitted(false);
    setScore(0);
    setShowResults(false);
    setUserAnswers([]);
  };

  const getOptionLetter = (index: number) => {
    return String.fromCharCode(65 + index); // A, B, C, D
  };

  const progressPercentage = ((currentIdx + 1) / questions.length) * 100;
  const finalPercentage = Math.round((score / questions.length) * 100);

  // Performance rating helper
  const getPerformanceFeedback = () => {
    if (finalPercentage >= 80) {
      return {
        class: 'excellent',
        title: 'Outstanding!',
        desc: 'You have shown perfect mastery of the subject material in this module. Ready to advance!'
      };
    } else if (finalPercentage >= 50) {
      return {
        class: 'good',
        title: 'Good job!',
        desc: 'You have a solid understanding of the concepts. A quick review of the takeaways will make you perfect.'
      };
    } else {
      return {
        class: 'poor',
        title: 'Keep learning!',
        desc: 'You should reread the lesson content and try the quiz again to solidify your knowledge.'
      };
    }
  };

  const feedback = getPerformanceFeedback();

  if (showResults) {
    return (
      <div className="glass-card results-card" style={{ '--percentage': finalPercentage } as React.CSSProperties}>
        <div className="score-circle">
          <div className="score-text">{score} / {questions.length}</div>
        </div>
        
        <div>
          <h2 className={`results-grade ${feedback.class}`}>{feedback.title}</h2>
          <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem', fontSize: '0.95rem', maxWidth: '480px' }}>
            {feedback.desc}
          </p>
        </div>

        <div className="results-summary-list">
          <h3 style={{ fontSize: '1.1rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.5rem' }}>
            Review Quiz Responses
          </h3>
          {questions.map((q, idx) => {
            const ans = userAnswers.find(item => item.questionIdx === idx);
            const isCorrect = ans?.correct ?? false;
            
            return (
              <div key={idx} className={`result-summary-item ${isCorrect ? 'correct' : 'incorrect'}`}>
                <p style={{ fontWeight: '600', marginBottom: '0.5rem', fontSize: '0.95rem' }}>
                  {idx + 1}. {q.question_text}
                </p>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem', fontSize: '0.85rem' }}>
                  <p>
                    <span style={{ color: 'var(--text-muted)' }}>Your choice: </span>
                    <span style={{ color: isCorrect ? 'var(--success)' : 'var(--error)', fontWeight: '500' }}>
                      {ans?.selected}
                    </span>
                  </p>
                  {!isCorrect && (
                    <p>
                      <span style={{ color: 'var(--text-muted)' }}>Correct: </span>
                      <span style={{ color: 'var(--success)', fontWeight: '500' }}>
                        {q.correct_answer}
                      </span>
                    </p>
                  )}
                  <p style={{ color: 'var(--text-secondary)', marginTop: '0.25rem', fontStyle: 'italic' }}>
                    <strong>Explanation:</strong> {q.explanation}
                  </p>
                </div>
              </div>
            );
          })}
        </div>

        <div style={{ display: 'flex', gap: '1rem', width: '100%', marginTop: '1rem' }}>
          <button className="btn btn-primary" style={{ flex: 1 }} onClick={handleRestart}>
            <RotateCcw size={18} /> Retake Quiz
          </button>
          {onClose && (
            <button className="btn btn-secondary" style={{ flex: 1 }} onClick={onClose}>
              Back to Lessons
            </button>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="glass-card">
      <div className="quiz-header">
        <div>
          <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            {moduleTitle}
          </span>
          <h3 style={{ fontSize: '1.25rem', marginTop: '0.25rem' }}>Module Quiz</h3>
        </div>
        <div style={{ fontSize: '0.9rem', color: 'var(--text-secondary)', fontWeight: 600 }}>
          Question {currentIdx + 1} of {questions.length}
        </div>
      </div>

      <div className="quiz-progress-bar">
        <div className="quiz-progress-fill" style={{ width: `${progressPercentage}%` }}></div>
      </div>

      <div className="question-card">
        <h2>{currentQuestion.question_text}</h2>

        {currentQuestion.question_type === 'short_answer' ? (
          <div style={{ marginBottom: '2rem' }}>
            <input
              type="text"
              value={selectedOption || ''}
              onChange={e => setSelectedOption(e.target.value)}
              placeholder="Type your answer here..."
              disabled={isSubmitted}
              style={{
                width: '100%',
                padding: '0.8rem 1.2rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-color)',
                backgroundColor: 'rgba(0, 0, 0, 0.2)',
                color: 'var(--text-primary)',
                fontSize: '1rem',
                outline: 'none',
                transition: 'border-color 0.2s'
              }}
            />
          </div>
        ) : (
          <div className="options-list">
            {currentQuestion.options.map((option, idx) => {
              const letter = getOptionLetter(idx);
              const isSelected = selectedOption === option;
              const isCorrect = option === currentQuestion.correct_answer;
              
              let btnClass = 'option-button';
              if (isSubmitted) {
                if (isCorrect) {
                  btnClass += ' correct';
                } else if (isSelected) {
                  btnClass += ' incorrect';
                }
              } else if (isSelected) {
                btnClass += ' selected';
              }

              return (
                <button
                  key={idx}
                  className={btnClass}
                  onClick={() => handleOptionSelect(option)}
                  disabled={isSubmitted}
                >
                  <span className="option-letter">{letter}</span>
                  <span style={{ flex: 1 }}>{option}</span>
                </button>
              );
            })}
          </div>
        )}

        {/* Action triggers */}
        {!isSubmitted ? (
          <button
            className="btn btn-primary"
            style={{ width: '100%' }}
            onClick={handleSubmit}
            disabled={!selectedOption}
          >
            Submit Answer
          </button>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
            <div className={`feedback-box ${selectedOption === currentQuestion.correct_answer ? 'correct' : 'incorrect'}`}>
              <div className="feedback-title">
                {selectedOption === currentQuestion.correct_answer ? (
                  <>
                    <CheckCircle2 size={20} />
                    <span>Correct Answer</span>
                  </>
                ) : (
                  <>
                    <XCircle size={20} />
                    <span>Incorrect Answer</span>
                  </>
                )}
              </div>
              <div className="feedback-explanation">
                {currentQuestion.explanation}
              </div>
            </div>
            
            <button
              className="btn btn-primary"
              style={{ width: '100%' }}
              onClick={handleNext}
            >
              {currentIdx < questions.length - 1 ? 'Next Question' : 'View Results'} <ArrowRight size={18} />
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
