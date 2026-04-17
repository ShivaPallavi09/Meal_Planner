import React, { useState, useEffect } from 'react';
import axios from 'axios';
import RecipeDisplay from './RecipeDisplay';
import { FiX } from 'react-icons/fi';

const API_BASE = 'http://localhost:8000/api';

function RecipeModal({ recipeId, onClose }) {
  const [recipe, setRecipe] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchRecipeDetails = async () => {
      setLoading(true);
      setError('');

      try {
        const response = await axios.get(`${API_BASE}/recipes/${recipeId}`);
        setRecipe(response.data);
      } catch (err) {
        setError('Failed to load recipe details');
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchRecipeDetails();
  }, [recipeId]);

  const handleBackdropClick = (e) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div className="modal-overlay" onClick={handleBackdropClick}>
      <div className="modal-content recipe-modal" onClick={e => e.stopPropagation()}>
        <button className="modal-close-button" onClick={onClose}>
          <FiX size={24} />
        </button>

        {loading && (
          <div className="loading-container">
            <span className="spinner"></span>
            <p>Loading recipe...</p>
          </div>
        )}

        {error && (
          <div className="error-alert">
            <p className="error-text">{error}</p>
          </div>
        )}

        {recipe && !loading && (
          <div className="modal-recipe-display">
            <RecipeDisplay recipe={recipe} />
          </div>
        )}
      </div>
    </div>
  );
}

export default RecipeModal;
