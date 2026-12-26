# Smart Study Planner - Developer Reference

## 🔧 Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│         User Interface (HTML Pages)                 │
│   index.html | task.html | weekly-plan.html         │
└────────────────────────┬────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────┐
│    Utility Layer (utils.js)                         │
│  ┌──────────────────────────────────────────────┐   │
│  │ • TaskManager Class                          │   │
│  │ • WeeklyPlanner Class                        │   │
│  │ • Date/Time Utilities                        │   │
│  │ • Notifications                              │   │
│  └──────────────────────────────────────────────┘   │
└────────────────────────┬────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────┐
│         Browser localStorage API                    │
│  • smart-study-tasks                                │
│  • smart-study-weekly-plans                         │
└─────────────────────────────────────────────────────┘
```

---

## 📚 TaskManager Class

### Constructor
```javascript
const taskManager = new TaskManager();
// Automatically loads tasks from localStorage on init
```

### Methods

#### Load Tasks
```javascript
taskManager.loadTasks()
// Returns: Array of task objects
// Usage: Reloads tasks from localStorage
```

#### Add Task
```javascript
taskManager.addTask({
  name: "DBMS Assignment",
  subject: "DBMS",
  priority: 1,
  status: "todo",
  deadlineDate: "2026-04-20",
  deadlineTime: "14:30",
  duration: 2,
  notes: "Chapter 1-3",
  phoneNumber: "+919999999999"
})
// Returns: New task object with auto-generated ID
```

#### Get Task by ID
```javascript
taskManager.getTaskById(1)
// Returns: Task object or undefined
// Type: Can be string "1" or number 1 (both work)
```

#### Update Task
```javascript
taskManager.updateTask(1, {
  name: "New Name",
  status: "completed"
})
// Returns: Updated task object
// Note: Only updates provided fields
```

#### Delete Task
```javascript
taskManager.deleteTask(1)
// Returns: Deleted task object
// Note: Automatically saves to localStorage
```

#### Mark as Done
```javascript
taskManager.markTaskDone(1)
// Shortcut: Updates status to "completed"
// Returns: Updated task object
```

#### Get All Tasks
```javascript
taskManager.getAllTasks()
// Returns: Array copy of all tasks
// Note: Returns copy, not reference
```

#### Get Today's Tasks
```javascript
taskManager.getTodayTasks()
// Returns: Tasks with today's date (not completed)
// Sorted: By deadline time (earliest first)
```

#### Get High Priority Tasks
```javascript
taskManager.getHighPriorityTasks(5)
// Returns: Max 5 high priority non-completed tasks
// Sorted: By deadline date
```

#### Get Recent Tasks
```javascript
taskManager.getRecentTasks(10)
// Returns: Last 10 added tasks (by ID)
```

#### Get Statistics
```javascript
taskManager.getStats()
// Returns: {
//   total: number,
//   completed: number,
//   pending: number,
//   highPriority: number
// }
```

#### Search Tasks
```javascript
taskManager.searchTasks("math")
// Returns: Tasks containing "math" in name/subject/notes
// Case: Insensitive search
```

#### Get Tasks by Filter
```javascript
taskManager.getTasksByPriority(1)          // By priority (1/2/3)
taskManager.getTasksByStatus("completed")  // By status
taskManager.getTasksBySubject("DBMS")      // By subject
// Returns: Filtered array of tasks
```

---

## 📅 WeeklyPlanner Class

### Constructor
```javascript
const weeklyPlanner = new WeeklyPlanner();
// Automatically loads plans from localStorage on init
```

### Methods

#### Get Week Plans
```javascript
weeklyPlanner.getWeekPlans()
// Returns: {
//   monday: "Plan text",
//   tuesday: "Plan text",
//   ...
//   sunday: "Plan text"
// }
// Note: Current week by default
```

#### Get Specific Day Plan
```javascript
weeklyPlanner.getDayPlan("monday")
// Returns: String with that day's plan
// Returns: Empty string if no plan
```

#### Save Day Plan
```javascript
weeklyPlanner.saveDayPlan("monday", "Study chapter 1")
// Note: Uses current week by default
// Note: Automatically saves to localStorage
```

#### Save All Week Plans
```javascript
weeklyPlanner.saveWeekPlans({
  monday: "Text",
  tuesday: "Text",
  wednesday: "Text",
  thursday: "Text",
  friday: "Text",
  saturday: "Text",
  sunday: "Text"
})
// Note: Uses current week by default
```

#### Clear Week
```javascript
weeklyPlanner.clearWeek()
// Deletes all plans for current week
// Returns: Nothing
```

#### Clear All
```javascript
weeklyPlanner.clearAll()
// Deletes all weekly plans (all weeks)
// Returns: Nothing
```

---

## ⏰ Date & Time Utilities

```javascript
// Format date to YYYY-MM-DD
formatLocalDate(new Date())          // "2026-04-15"

// Get today's date
getTodayDate()                        // "2026-04-15"

// Format time for display
formatTime("14:30")                   // "2:30 PM"

// Check if deadline is overdue
isOverdue("2026-04-10", "14:30")      // true/false

// Check if date is today
isToday("2026-04-15")                 // true/false

// Get all days of current week
getWeekDates()                        // {
// monday: {full: "2026-04-13", display: "13 Apr"},
// ...
// }

// Get Monday of current week
getWeekStartDate()                    // "2026-04-13"

// Get Monday date object
getCurrentWeekMonday()                // Date object

// Show notification
showNotification("Success!", "success")   // "success", "error", "info"
```

---

## 📝 HTML Structure

### Task Page (task.html)

```html
<!-- Hidden ID field for editing -->
<input type="hidden" id="taskId">

<!-- Form fields (standard HTML) -->
<input id="taskName" type="text" required>
<input id="taskSubject" type="text" required>
<select id="taskPriority">
  <option value="1">High</option>
  <option value="2">Medium</option>
  <option value="3">Low</option>
</select>
<select id="taskStatus">
  <option value="todo">To Do</option>
  <option value="in_progress">In Progress</option>
  <option value="completed">Completed</option>
</select>
<input id="taskDate" type="date" required>
<input id="taskTime" type="time" required>
<input id="taskPhone" type="tel" required>
<input id="taskDuration" type="number" required>
<textarea id="taskNotes"></textarea>

<!-- Buttons -->
<button id="submitBtn">Add Task</button>
<button id="btnClear">Clear</button>
```

### Weekly Plan Page (weekly-plan.html)

```html
<!-- One textarea per day -->
<textarea id="monday" placeholder="Monday plan..."></textarea>
<textarea id="tuesday" placeholder="Tuesday plan..."></textarea>
<!-- ... for all 7 days -->
<textarea id="sunday" placeholder="Sunday plan..."></textarea>

<!-- Buttons -->
<button onclick="clearWeek()">Clear Week</button>
<button onclick="saveAllDays()">Save All</button>
```

### Dashboard (index.html)

```html
<!-- Stats cards -->
<div id="totalTasks">0</div>
<div id="completedTasks">0</div>
<div id="pendingTasks">0</div>
<div id="highPriorityTasks">0</div>

<!-- Today's plan -->
<div id="todayWeeklyPlanContent"></div>

<!-- Upcoming tasks -->
<div id="nextUpTasks"></div>

<!-- Recent activity -->
<div id="recentActivity"></div>

<!-- Progress ring -->
<div id="ringPct">0%</div>
<circle id="ringFill"></circle>
```

---

## 🎨 Extending the System

### Add New Task Field

1. **Add input to task.html**:
```html
<input id="taskCategory" type="text" placeholder="Category">
```

2. **Update TaskManager.addTask()**:
```javascript
addTask(taskData) {
  const newTask = {
    // ... existing fields ...
    category: taskData.category || ""
  };
  // ... rest of code
}
```

3. **Update task.html script**:
```javascript
function getFormData() {
  return {
    // ... existing fields ...
    category: document.getElementById("taskCategory").value
  };
}

function populateFormWithTask(task) {
  // ... existing code ...
  document.getElementById("taskCategory").value = task.category || "";
}
```

### Add New Task Status

1. **Update task.html select**:
```html
<select id="taskStatus" required>
  <option value="todo">To Do</option>
  <option value="in_progress">In Progress</option>
  <option value="blocked">Blocked</option>  <!-- New -->
  <option value="completed">Completed</option>
</select>
```

2. **Update dashboard filters** if needed:
```javascript
const blocked = tasks.filter(t => t.status === "blocked").length;
```

### Add Search Feature

```javascript
// In dashboard or search page
function searchTasks(keyword) {
  const results = taskManager.searchTasks(keyword);
  displayResults(results);
}
```

### Add Export Feature

```javascript
function exportTasksAsJSON() {
  const tasks = taskManager.getAllTasks();
  const json = JSON.stringify(tasks, null, 2);
  downloadJSON(json, 'tasks.json');
}

function downloadJSON(json, filename) {
  const element = document.createElement('a');
  element.setAttribute('href', 'data:text/plain;charset=utf-8,' + encodeURIComponent(json));
  element.setAttribute('download', filename);
  element.click();
}
```

### Add Import Feature

```javascript
function importTasksFromJSON(file) {
  const reader = new FileReader();
  reader.onload = (e) => {
    const tasks = JSON.parse(e.target.result);
    tasks.forEach(task => {
      // Ensure ID is unique
      task.id = String(taskManager.generateId());
      taskManager.addTask(task);
    });
  };
  reader.readAsText(file);
}
```

---

## 🧪 Testing

### Test Adding a Task
```javascript
taskManager.addTask({
  name: "Test Task",
  subject: "Test",
  priority: 1,
  status: "todo",
  deadlineDate: "2026-04-20",
  deadlineTime: "14:30",
  duration: 1,
  notes: "Test",
  phoneNumber: "+91000000000"
})
// Check localStorage
JSON.parse(localStorage.getItem('smart-study-tasks'))
```

### Test Updating
```javascript
const task = taskManager.getTaskById(1);
console.log("Before:", task);
taskManager.updateTask(1, {status: "completed"});
const updated = taskManager.getTaskById(1);
console.log("After:", updated);
```

### Test Weekly Plans
```javascript
weeklyPlanner.saveDayPlan("monday", "Test plan");
console.log(weeklyPlanner.getDayPlan("monday"));
// Check localStorage
JSON.parse(localStorage.getItem('smart-study-weekly-plans'))
```

---

## 🐛 Debugging

### Enable Logging
```javascript
// Add to utils.js for debugging
const DEBUG = true;

function log(...args) {
  if (DEBUG) console.log(...args);
}

// Use in code
log("Task loaded:", task);
log("Week plans:", weeklyPlanner.getWeekPlans());
```

### Check Instance State
```javascript
console.log(taskManager.tasks)           // All tasks in memory
console.log(weeklyPlanner.plans)         // All plans in memory
console.log(taskManager.getAllTasks())   // Copy of all tasks
```

### Monitor localStorage Changes
```javascript
// Add to console to monitor
setInterval(() => {
  console.log("localStorage tasks:", 
    JSON.parse(localStorage.getItem('smart-study-tasks')).length + " items");
}, 5000);
```

---

## 📊 Data Flow Diagram

```
User fills form
      ↓
Form submission → getFormData()
      ↓
Validate data → showNotification(error)
      ↓
taskManager.addTask(data)
      ↓
Generate ID → {id: "1", ...data}
      ↓
Add to taskManager.tasks array
      ↓
Save to localStorage['smart-study-tasks']
      ↓
showNotification("Success", "success")
      ↓
Redirect to all-tasks page
```

---

## 🔐 Data Integrity

- All IDs are strings for consistency
- All dates in YYYY-MM-DD format
- All times in HH:MM format (24-hour)
- All changes auto-save to localStorage
- IDs are unique and auto-incrementing
- No data migration needed on updates

---

## ⚡ Performance Notes

- All operations are O(n) at worst (simple linear arrays)
- Searches are case-insensitive string matching
- No external dependencies (pure JavaScript)
- localStorage has ~5-10MB limit per domain
- Suitable for 10,000+ tasks without issues

---

## 📦 Deployment

1. No build process needed
2. No npm dependencies
3. Just copy files to server
4. Works in any browser with localStorage support
5. No API server required

---

**This is a complete, self-contained frontend application.** 🚀
