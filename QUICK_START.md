# Smart Study Planner - Quick Start Guide

> This guide describes the old localStorage-only version and is outdated. Use
> [MULTI_USER_SETUP.md](./MULTI_USER_SETUP.md) for the current Flask/MySQL setup.

## 🚀 Get Started in 30 Seconds

### What's New?
✅ 100% localStorage-based (no backend needed)  
✅ All features working perfectly  
✅ No more errors or missing data  
✅ Instant save & fast performance  

---

## 📖 The 3 Main Pages

### 1️⃣ **Dashboard** (`index.html`)
- See all your statistics
- View upcoming tasks
- Today's deadlines and plan
- Click "New Task" to add tasks

### 2️⃣ **Add/Edit Tasks** (`task.html`)
- **Adding**: Go to "Add Task" page, fill form, click "Add"
- **Editing**: Click "Edit" button on any task card
- **Form**: Name, Subject, Priority, Date, Time, Duration, Phone, Notes

### 3️⃣ **Weekly Plan** (`weekly-plan.html`)
- Plan each day (Monday-Sunday)
- Auto-saves every 1 second
- Click "Clear Week" to delete all plans

---

## 🎯 Quick Tutorial

### Add Your First Task:
```
1. Click "Add Task" in sidebar
2. Fill: Name = "My First Task"
3.        Subject = "Math"
4.        Priority = "High"
5.        Date = (pick any date)
6.        Time = "14:30"
7.        Phone = "+919999999999"
8. Click "Add Task"
9. Refresh dashboard → see your task!
```

### Edit a Task:
```
1. Dashboard → find your task
2. Click "Edit" button
3. Change anything
4. Click "Update Task"
5. Done!
```

### Plan Your Week:
```
1. Go to "Weekly Plan"
2. Type in each day's plan
3. (auto-saves after 1 second)
4. Refresh page → data still there!
```

---

## 💾 Your Data Location

Everything is stored in browser's localStorage:
- `smart-study-tasks` → All your tasks
- `smart-study-weekly-plans` → All your weekly plans

**Data persists**: Even if you close the browser, data stays!  
**Offline works**: No internet? No problem! Everything is local.  

---

## 📊 Dashboard Stats

| Card | Shows |
|------|-------|
| 📋 Total Tasks | How many tasks you have |
| ✅ Completed | How many done |
| ⏳ Pending | How many left |
| 🚨 High Priority | How many urgent |

Plus:
- 🎯 Next Up Tasks (sorted by deadline)
- 📈 Overall Progress (pie chart)
- 📌 Today's Deadlines
- ✍️ Today's Plan

---

## ⌨️ All the Buttons That Work

✅ **Add Task** → Creates new task  
✅ **Edit/Pencil Icon** → Edit that task  
✅ **Delete/Trash Icon** → Remove task  
✅ **Done/Checkmark** → Mark completed  
✅ **Save All** → Save weekly plan  
✅ **Clear Week** → Delete all plans  
✅ **New Task** → Add from dashboard  

---

## 🆘 Troubleshooting

| Problem | Solution |
|---------|----------|
| Task not showing | Refresh page (dashboard auto-updates every 30s) |
| Can't edit task | Click the "Edit" button, or use URL: `task.html?edit=1` |
| Data disappeared | Check if you cleared browser cache |
| Form won't submit | Make sure all required fields (* ) are filled |

---

## 👀 Check Your Data

Open browser console (`F12`) and paste:

```javascript
// View all tasks
JSON.parse(localStorage.getItem('smart-study-tasks'))

// View weekly plans
JSON.parse(localStorage.getItem('smart-study-weekly-plans'))
```

---

## ✨ That's It!

You're all set! Your Smart Study Planner is ready to use.  
Start by creating your first task and planning your week! 🎯

**Questions?** Check `REFACTORING_GUIDE.md` for detailed documentation.
