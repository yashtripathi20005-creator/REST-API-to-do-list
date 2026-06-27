from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime
import os

# Initialize Flask app
app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///todo.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JSON_SORT_KEYS'] = False

# Initialize extensions
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Models
class Todo(db.Model):
    __tablename__ = 'todos'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    completed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'completed': self.completed,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f'<Todo {self.title}>'

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(400)
def bad_request(error):
    return jsonify({'error': 'Bad request'}), 400

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Routes
@app.route('/')
def home():
    return jsonify({
        'message': 'Welcome to the Todo API',
        'endpoints': {
            'GET /todos': 'Get all todos',
            'GET /todos/<id>': 'Get a specific todo',
            'POST /todos': 'Create a new todo',
            'PUT /todos/<id>': 'Update a todo',
            'DELETE /todos/<id>': 'Delete a todo',
            'PATCH /todos/<id>/complete': 'Mark a todo as complete'
        }
    })

# GET all todos
@app.route('/todos', methods=['GET'])
def get_todos():
    """Get all todos with optional filtering"""
    # Get query parameters
    completed = request.args.get('completed')
    limit = request.args.get('limit', default=100, type=int)
    offset = request.args.get('offset', default=0, type=int)

    # Build query
    query = Todo.query

    if completed is not None:
        if completed.lower() in ['true', '1', 'yes']:
            query = query.filter_by(completed=True)
        elif completed.lower() in ['false', '0', 'no']:
            query = query.filter_by(completed=False)

    # Paginate
    todos = query.order_by(Todo.created_at.desc()).limit(limit).offset(offset).all()

    return jsonify({
        'todos': [todo.to_dict() for todo in todos],
        'count': len(todos),
        'limit': limit,
        'offset': offset
    })

# GET a specific todo
@app.route('/todos/<int:id>', methods=['GET'])
def get_todo(id):
    """Get a specific todo by ID"""
    todo = Todo.query.get(id)
    if not todo:
        return jsonify({'error': 'Todo not found'}), 404
    return jsonify(todo.to_dict())

# POST create a new todo
@app.route('/todos', methods=['POST'])
def create_todo():
    """Create a new todo"""
    data = request.get_json()

    # Validate required fields
    if not data or 'title' not in data:
        return jsonify({'error': 'Title is required'}), 400

    # Create new todo
    todo = Todo(
        title=data['title'],
        description=data.get('description', ''),
        completed=data.get('completed', False)
    )

    try:
        db.session.add(todo)
        db.session.commit()
        return jsonify(todo.to_dict()), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# PUT update a todo
@app.route('/todos/<int:id>', methods=['PUT'])
def update_todo(id):
    """Update an existing todo"""
    todo = Todo.query.get(id)
    if not todo:
        return jsonify({'error': 'Todo not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400

    # Update fields
    if 'title' in data:
        todo.title = data['title']
    if 'description' in data:
        todo.description = data['description']
    if 'completed' in data:
        todo.completed = data['completed']

    try:
        db.session.commit()
        return jsonify(todo.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# PATCH mark todo as complete
@app.route('/todos/<int:id>/complete', methods=['PATCH'])
def complete_todo(id):
    """Mark a todo as complete"""
    todo = Todo.query.get(id)
    if not todo:
        return jsonify({'error': 'Todo not found'}), 404

    todo.completed = True

    try:
        db.session.commit()
        return jsonify(todo.to_dict())
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# DELETE a todo
@app.route('/todos/<int:id>', methods=['DELETE'])
def delete_todo(id):
    """Delete a todo"""
    todo = Todo.query.get(id)
    if not todo:
        return jsonify({'error': 'Todo not found'}), 404

    try:
        db.session.delete(todo)
        db.session.commit()
        return jsonify({'message': 'Todo deleted successfully'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# DELETE all completed todos
@app.route('/todos/clear-completed', methods=['DELETE'])
def clear_completed():
    """Delete all completed todos"""
    try:
        deleted = Todo.query.filter_by(completed=True).delete()
        db.session.commit()
        return jsonify({
            'message': f'Deleted {deleted} completed todos',
            'deleted_count': deleted
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

# Create tables
@app.cli.command('init-db')
def init_db():
    """Initialize the database"""
    db.create_all()
    print('Database initialized successfully!')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
