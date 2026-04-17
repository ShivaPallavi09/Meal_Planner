import React, { useState, useEffect } from 'react';
import axios from 'axios';
import RecipeModal from './RecipeModal';
import { FiTrash2, FiEye } from 'react-icons/fi';

const API_BASE = 'http://localhost:8000/api';

function SavedRecipes({ refreshTrigger, onRecipesUpdated }) {
  const [recipes, setRecipes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [selectedRecipe, setSelectedRecipe] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null);

  useEffect(() => {
    fetchRecipes();
  }, [refreshTrigger]);

  const fetchRecipes = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await axios.get(`${API_BASE}/recipes`);
      setRecipes(response.data);
    } catch (err) {
      setError('Failed to load recipes. Please try again.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await axios.delete(`${API_BASE}/recipes/${id}`);
      setRecipes(recipes.filter(r => r.id !== id));
      setDeleteConfirm(null);

      if (onRecipesUpdated) {
        onRecipesUpdated();
      }
    } catch (err) {
      setError('Failed to delete recipe. Please try again.');
      console.error(err);
    }
  };

  const formatDate = (dateString) => {
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
    } catch {
      return dateString;
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <span className="spinner"></span>
        <p>Loading recipes...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-alert">
        <p className="error-text">{error}</p>
        <button onClick={fetchRecipes} className="retry-button">Retry</button>
      </div>
    );
  }

  if (recipes.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">📚</div>
        <h3>No Saved Recipes Yet</h3>
        <p>Extract a recipe from a URL to get started!</p>
      </div>
    );
  }

  return (
    <div className="saved-recipes-container">
      <div className="recipes-header">
        <h2>Saved Recipes ({recipes.length})</h2>
      </div>

      <div className="recipes-table-wrapper">
        <table className="recipes-table">
          <thead>
            <tr>
              <th>Title</th>
              <th>Cuisine</th>
              <th>Difficulty</th>
              <th>Date Extracted</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {recipes.map((recipe) => (
              <tr key={recipe.id}>
                <td className="recipe-title">{recipe.title}</td>
                <td>{recipe.cuisine || 'Not specified'}</td>
                <td>
                  <span className={`difficulty-badge difficulty-${recipe.difficulty?.toLowerCase() || 'unknown'}`}>
                    {recipe.difficulty || 'Unknown'}
                  </span>
                </td>
                <td>{formatDate(recipe.created_at)}</td>
                <td className="actions-cell">
                  <button
                    onClick={() => setSelectedRecipe(recipe.id)}
                    className="action-button view-button"
                    title="View details"
                  >
                    <FiEye />
                  </button>
                  <button
                    onClick={() => setDeleteConfirm(recipe.id)}
                    className="action-button delete-button"
                    title="Delete recipe"
                  >
                    <FiTrash2 />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selectedRecipe && (
        <RecipeModal
          recipeId={selectedRecipe}
          onClose={() => setSelectedRecipe(null)}
        />
      )}

      {deleteConfirm && (
        <div className="modal-overlay" onClick={() => setDeleteConfirm(null)}>
          <div className="modal-content delete-confirm-modal" onClick={e => e.stopPropagation()}>
            <h3>Delete Recipe?</h3>
            <p>This action cannot be undone.</p>
            <div className="modal-actions">
              <button
                onClick={() => setDeleteConfirm(null)}
                className="modal-button cancel-button"
              >
                Cancel
              </button>
              <button
                onClick={() => handleDelete(deleteConfirm)}
                className="modal-button delete-button"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default SavedRecipes;
