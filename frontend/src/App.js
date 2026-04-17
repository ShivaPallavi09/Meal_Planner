import React, { useState } from 'react';
import ExtractRecipe from './components/ExtractRecipe';
import SavedRecipes from './components/SavedRecipes';
import MealPlanner from './components/MealPlanner';
import { GiCookingPot } from 'react-icons/gi';
import './styles/App.css';

function App() {
  const [activeTab, setActiveTab] = useState('extract');
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const handleRecipeExtracted = () => {
    setActiveTab('saved');
    setRefreshTrigger(prev => prev + 1);
  };

  const handleRecipesUpdated = () => {
    setRefreshTrigger(prev => prev + 1);
  };

  return (
    <div className="app">
      <header className="app-header">
        <div className="header-content">
          <div className="header-title">
            <GiCookingPot className="header-icon" />
            <h1>Recipe Extractor & Meal Planner</h1>
          </div>
          <p className="header-subtitle">Extract recipes from URLs and plan your meals</p>
        </div>
      </header>

      <nav className="tab-navigation">
        <button
          className={`tab-button ${activeTab === 'extract' ? 'active' : ''}`}
          onClick={() => setActiveTab('extract')}
        >
          Extract Recipe
        </button>
        <button
          className={`tab-button ${activeTab === 'saved' ? 'active' : ''}`}
          onClick={() => setActiveTab('saved')}
        >
          Saved Recipes
        </button>
        <button
          className={`tab-button ${activeTab === 'meal-plan' ? 'active' : ''}`}
          onClick={() => setActiveTab('meal-plan')}
        >
          Meal Planner
        </button>
      </nav>

      <main className="app-content">
        {activeTab === 'extract' && (
          <ExtractRecipe onRecipeExtracted={handleRecipeExtracted} />
        )}
        {activeTab === 'saved' && (
          <SavedRecipes refreshTrigger={refreshTrigger} onRecipesUpdated={handleRecipesUpdated} />
        )}
        {activeTab === 'meal-plan' && (
          <MealPlanner refreshTrigger={refreshTrigger} />
        )}
      </main>
    </div>
  );
}

export default App;
