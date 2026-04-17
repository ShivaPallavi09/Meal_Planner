import React from 'react';
import { FiClock, FiUsers, FiTrendingUp } from 'react-icons/fi';

function RecipeDisplay({ recipe }) {
  if (!recipe) {
    return <div className="empty-state">No recipe data available</div>;
  }

  const renderNutrition = () => {
    if (!recipe.nutrition) return null;

    const nutrition = recipe.nutrition;
    const calNum = parseInt(String(nutrition.calories).replace(/[^0-9]/g, '')) || 0;
    const maxCalories = 2000;

    return (
      <div className="nutrition-card card">
        <h3 className="card-title">Nutrition Information</h3>
        <div className="nutrition-grid">
          {nutrition.calories && (
            <div className="nutrition-item">
              <div className="nutrition-label">Calories</div>
              <div className="nutrition-bar">
                <div
                  className="nutrition-fill calories-fill"
                  style={{ width: `${Math.min((calNum / maxCalories) * 100, 100)}%` }}
                ></div>
              </div>
              <div className="nutrition-value">{nutrition.calories}</div>
            </div>
          )}

          {nutrition.protein && (
            <div className="nutrition-item">
              <div className="nutrition-label">Protein</div>
              <div className="nutrition-value">{nutrition.protein}</div>
            </div>
          )}

          {nutrition.carbs && (
            <div className="nutrition-item">
              <div className="nutrition-label">Carbs</div>
              <div className="nutrition-value">{nutrition.carbs}</div>
            </div>
          )}

          {nutrition.fat && (
            <div className="nutrition-item">
              <div className="nutrition-label">Fat</div>
              <div className="nutrition-value">{nutrition.fat}</div>
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderIngredients = () => {
    if (!recipe.ingredients || recipe.ingredients.length === 0) {
      return null;
    }

    return (
      <div className="ingredients-card card">
        <h3 className="card-title">Ingredients</h3>
        <table className="ingredients-table">
          <thead>
            <tr>
              <th>Quantity</th>
              <th>Unit</th>
              <th>Item</th>
            </tr>
          </thead>
          <tbody>
            {recipe.ingredients.map((ing, idx) => (
              <tr key={idx}>
                <td className="quantity">{ing.quantity || '-'}</td>
                <td className="unit">{ing.unit || '-'}</td>
                <td className="item">{ing.item || ing.name || 'Unknown'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  const renderInstructions = () => {
    if (!recipe.instructions || recipe.instructions.length === 0) {
      return null;
    }

    return (
      <div className="instructions-card card">
        <h3 className="card-title">Instructions</h3>
        <ol className="instructions-list">
          {recipe.instructions.map((instruction, idx) => (
            <li key={idx} className="instruction-step">
              {instruction}
            </li>
          ))}
        </ol>
      </div>
    );
  };

  const renderSubstitutions = () => {
    if (!recipe.substitutions || recipe.substitutions.length === 0) {
      return null;
    }

    return (
      <div className="substitutions-card card">
        <h3 className="card-title">Ingredient Substitutions</h3>
        <div className="substitutions-list">
          {recipe.substitutions.map((sub, idx) => (
            <div key={idx} className="substitution-item">
              <span className="sub-icon">💡</span>
              <span className="sub-text">{typeof sub === 'string' ? sub : `Replace ${sub.original} with ${sub.replacement}`}</span>
            </div>
          ))}
        </div>
      </div>
    );
  };

  const renderShoppingList = () => {
    if (!recipe.shopping_list) {
      return null;
    }

    const categories = recipe.shopping_list;

    return (
      <div className="shopping-list-card card">
        <h3 className="card-title">Shopping List</h3>
        <div className="shopping-categories">
          {Object.entries(categories).map(([category, items]) => {
            if (!items || items.length === 0) return null;

            return (
              <div key={category} className="shopping-category">
                <h4 className="category-title">{category.charAt(0).toUpperCase() + category.slice(1)}</h4>
                <ul className="shopping-items">
                  {items.map((item, idx) => (
                    <li key={idx} className="shopping-item">
                      <input type="checkbox" id={`item-${category}-${idx}`} />
                      <label htmlFor={`item-${category}-${idx}`}>{item}</label>
                    </li>
                  ))}
                </ul>
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  const renderRelatedRecipes = () => {
    if (!recipe.related_recipes || recipe.related_recipes.length === 0) {
      return null;
    }

    return (
      <div className="related-recipes-card card">
        <h3 className="card-title">Related Recipes</h3>
        <div className="related-recipes-grid">
          {recipe.related_recipes.slice(0, 3).map((related, idx) => (
            <div key={idx} className="related-recipe-item">
              <div className="recipe-card-small">
                <h4>{typeof related === 'string' ? related : related.title}</h4>
                {related.description && <p>{related.description}</p>}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <div className="recipe-display">
      <div className="summary-card card">
        <h2 className="recipe-title">{recipe.title}</h2>

        <div className="recipe-metadata">
          <div className="metadata-item">
            <span className="label">Cuisine:</span>
            <span className="value">{recipe.cuisine || 'Not specified'}</span>
          </div>
          <div className="metadata-item">
            <span className="label">Difficulty:</span>
            <span className={`difficulty-badge difficulty-${recipe.difficulty?.toLowerCase() || 'unknown'}`}>
              {recipe.difficulty || 'Unknown'}
            </span>
          </div>
        </div>

        <div className="timing-grid">
          {recipe.prep_time && (
            <div className="timing-item">
              <FiClock className="timing-icon" />
              <div>
                <div className="timing-label">Prep Time</div>
                <div className="timing-value">{recipe.prep_time} mins</div>
              </div>
            </div>
          )}

          {recipe.cook_time && (
            <div className="timing-item">
              <FiClock className="timing-icon" />
              <div>
                <div className="timing-label">Cook Time</div>
                <div className="timing-value">{recipe.cook_time} mins</div>
              </div>
            </div>
          )}

          {recipe.total_time && (
            <div className="timing-item">
              <FiTrendingUp className="timing-icon" />
              <div>
                <div className="timing-label">Total Time</div>
                <div className="timing-value">{recipe.total_time} mins</div>
              </div>
            </div>
          )}

          {recipe.servings && (
            <div className="timing-item">
              <FiUsers className="timing-icon" />
              <div>
                <div className="timing-label">Servings</div>
                <div className="timing-value">{recipe.servings}</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {renderIngredients()}
      {renderInstructions()}
      {renderNutrition()}
      {renderSubstitutions()}
      {renderShoppingList()}
      {renderRelatedRecipes()}
    </div>
  );
}

export default RecipeDisplay;
