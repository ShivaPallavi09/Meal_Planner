import React, { useState } from 'react';
import axios from 'axios';
import RecipeDisplay from './RecipeDisplay';
import { FiArrowRight } from 'react-icons/fi';

const API_BASE = 'http://localhost:8000/api';

function ExtractRecipe({ onRecipeExtracted }) {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [recipe, setRecipe] = useState(null);

  const handleExtract = async (e) => {
    e.preventDefault();

    if (!url.trim()) {
      setError('Please enter a valid URL');
      return;
    }

    setLoading(true);
    setError('');
    setRecipe(null);

    try {
      const response = await axios.post(`${API_BASE}/extract`, {
        url: url.trim()
      });

      setRecipe(response.data);
      setUrl('');

      if (onRecipeExtracted) {
        onRecipeExtracted();
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Failed to extract recipe. Please check the URL and try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="extract-recipe-container">
      <div className="extract-recipe-form-section">
        <form onSubmit={handleExtract} className="extract-form">
          <div className="form-group">
            <label htmlFor="recipe-url" className="form-label">Recipe URL</label>
            <input
              id="recipe-url"
              type="url"
              placeholder="Enter recipe blog URL..."
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              disabled={loading}
              className="form-input"
            />
          </div>

          <button
            type="submit"
            disabled={loading || !url.trim()}
            className="extract-button"
          >
            {loading ? (
              <>
                <span className="spinner"></span>
                Extracting...
              </>
            ) : (
              <>
                Extract Recipe
                <FiArrowRight className="button-icon" />
              </>
            )}
          </button>
        </form>

        {error && (
          <div className="error-alert">
            <p className="error-text">{error}</p>
          </div>
        )}
      </div>

      {recipe && (
        <div className="extracted-recipe-section">
          <h2 className="section-title">Extracted Recipe</h2>
          <RecipeDisplay recipe={recipe} />
        </div>
      )}

      {!recipe && !loading && !error && (
        <div className="empty-state">
          <div className="empty-state-icon">🔗</div>
          <h3>Extract a Recipe</h3>
          <p>Paste a recipe blog URL above to extract and save the recipe details.</p>
        </div>
      )}
    </div>
  );
}

export default ExtractRecipe;
