import React, { createContext, useContext, useState, useEffect } from 'react';

interface FeedbackContextType {
  falsePositives: number;
  truePositives: number;
  incrementFalsePositives: () => void;
  incrementTruePositives: () => void;
  resetFeedback: () => void;
}

const FeedbackContext = createContext<FeedbackContextType | undefined>(undefined);

export const FeedbackProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Initialize state from localStorage or default to 0
  const [falsePositives, setFalsePositives] = useState(() => {
    const saved = localStorage.getItem('falsePositives');
    return saved ? parseInt(saved, 10) : 0;
  });
  
  const [truePositives, setTruePositives] = useState(() => {
    const saved = localStorage.getItem('truePositives');
    return saved ? parseInt(saved, 10) : 0;
  });

  // Update localStorage when counters change
  useEffect(() => {
    localStorage.setItem('falsePositives', falsePositives.toString());
  }, [falsePositives]);

  useEffect(() => {
    localStorage.setItem('truePositives', truePositives.toString());
  }, [truePositives]);

  const incrementFalsePositives = () => {
    setFalsePositives(prev => prev + 1);
  };

  const incrementTruePositives = () => {
    setTruePositives(prev => prev + 1);
  };

  const resetFeedback = () => {
    setFalsePositives(0);
    setTruePositives(0);
    localStorage.setItem('falsePositives', '0');
    localStorage.setItem('truePositives', '0');
  };

  return (
    <FeedbackContext.Provider
      value={{
        falsePositives,
        truePositives,
        incrementFalsePositives,
        incrementTruePositives,
        resetFeedback,
      }}
    >
      {children}
    </FeedbackContext.Provider>
  );
};

export const useFeedback = () => {
  const context = useContext(FeedbackContext);
  if (context === undefined) {
    throw new Error('useFeedback must be used within a FeedbackProvider');
  }
  return context;
}; 