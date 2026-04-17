"""SQLAlchemy models."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from .database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    url = Column(String(500), unique=True, nullable=False)
    title = Column(String(300))
    cuisine = Column(String(100))
    difficulty = Column(String(50))
    prep_time = Column(String(50))
    cook_time = Column(String(50))
    total_time = Column(String(50))
    servings = Column(String(50))
    ingredients = Column(JSON)  # List of {quantity, unit, item}
    instructions = Column(JSON)  # List of strings
    nutrition = Column(JSON)  # {calories, protein, carbs, fat}
    substitutions = Column(JSON)  # List of strings
    shopping_list = Column(JSON)  # {dairy, produce, pantry, meat, grains, spices}
    related_recipes = Column(JSON)  # List of {title, description}
    raw_html = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
