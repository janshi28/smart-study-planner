/**
 * graph.js (ADSA - Advanced Data Structures & Algorithms)
 * =========================================================
 * Implements:
 *  1. DAG (Directed Acyclic Graph) — adjacency list representation
 *  2. Topological Sort — Kahn's Algorithm (BFS-based), O(V + E)
 *  3. Cycle Detection — DFS-based, O(V + E)
 *  4. Binary Search — on sorted task array, O(log n)
 *  5. HashMap (Task Index) — O(1) average lookup by task ID
 *
 * All structures are exposed via window.SSP_GRAPH for use
 * across pages without ES module bundling.
 */

// ─────────────────────────────────────────────
// 1. HASH MAP — O(1) task lookup by ID
// ─────────────────────────────────────────────

/**
 * TaskHashMap wraps a JS Map for O(1) average-case task access by id.
 * Useful when repeatedly looking up tasks from dependency lists.
 *
 * Time Complexity:
 *   set / get / has / delete → O(1) average
 *   build from array         → O(n)
 */
class TaskHashMap {
  constructor() {
    this._map = new Map();
  }

  /** Build the map from an array of task objects (each must have .id) */
  static fromArray(tasks) {
    const m = new TaskHashMap();
    for (const t of tasks) m.set(t.id, t);
    return m;
  }

  set(id, task)  { this._map.set(id, task); return this; }
  get(id)        { return this._map.get(id) ?? null; }
  has(id)        { return this._map.has(id); }
  delete(id)     { return this._map.delete(id); }
  size()         { return this._map.size; }
  values()       { return [...this._map.values()]; }
  keys()         { return [...this._map.keys()]; }
}

// ─────────────────────────────────────────────
// 2. DAG — Directed Acyclic Graph
// ─────────────────────────────────────────────

/**
 * TaskDAG models task dependencies as a directed graph.
 *
 * Edge direction: A → B means "A must be completed before B"
 * (i.e. B depends on A).
 *
 * Internally stored as an adjacency list (Map<id, Set<id>>)
 * and an in-degree map for Kahn's algorithm.
 *
 * Space Complexity: O(V + E)
 *   V = number of tasks, E = number of dependency edges
 */
class TaskDAG {
  constructor() {
    /** adjacency: id → Set of ids that depend ON this node */
    this._adj = new Map();
    /** reverse: id → Set of ids this node depends on (predecessors) */
    this._pred = new Map();
    /** in-degree for Kahn's algorithm */
    this._inDegree = new Map();
    /** all node ids */
    this._nodes = new Set();
  }

  /** Add a task node (must be called for every task) */
  addNode(id) {
    if (!this._nodes.has(id)) {
      this._nodes.add(id);
      if (!this._adj.has(id))      this._adj.set(id, new Set());
      if (!this._pred.has(id))     this._pred.set(id, new Set());
      if (!this._inDegree.has(id)) this._inDegree.set(id, 0);
    }
  }

  /**
   * Add a directed edge: fromId → toId
   * Meaning: task toId depends on task fromId
   * (fromId must finish before toId starts)
   */
  addEdge(fromId, toId) {
    this.addNode(fromId);
    this.addNode(toId);
    if (!this._adj.get(fromId).has(toId)) {
      this._adj.get(fromId).add(toId);
      this._pred.get(toId).add(fromId);
      this._inDegree.set(toId, (this._inDegree.get(toId) || 0) + 1);
    }
  }

  nodeCount()  { return this._nodes.size; }
  edgeCount()  {
    let c = 0;
    this._adj.forEach(s => { c += s.size; });
    return c;
  }

  predecessorsOf(id) { return [...(this._pred.get(id) || [])]; }
  successorsOf(id)   { return [...(this._adj.get(id)  || [])]; }
  inDegreeOf(id)     { return this._inDegree.get(id) || 0; }

  /**
   * Build a TaskDAG from an array of task objects.
   * Each task may have a `dependsOn` field: array of prerequisite task IDs.
   *
   * Time: O(V + E)
   */
  static fromTasks(tasks) {
    const dag = new TaskDAG();
    for (const t of tasks) dag.addNode(t.id);
    for (const t of tasks) {
      const deps = Array.isArray(t.dependsOn) ? t.dependsOn : [];
      for (const depId of deps) {
        if (dag._nodes.has(depId)) {
          dag.addEdge(depId, t.id); // depId must finish before t
        }
      }
    }
    return dag;
  }
}

// ─────────────────────────────────────────────
// 3. TOPOLOGICAL SORT — Kahn's Algorithm
// ─────────────────────────────────────────────

/**
 * Performs a topological sort using Kahn's BFS-based algorithm.
 *
 * Returns:
 *   { order: number[], hasCycle: boolean, cycleNodes: number[] }
 *
 *   order      — array of task IDs in valid execution order
 *   hasCycle   — true if a dependency cycle exists (order will be partial)
 *   cycleNodes — IDs involved in cycles (could not be scheduled)
 *
 * Time Complexity:  O(V + E)  — visits every node and edge once
 * Space Complexity: O(V)      — queue + in-degree copy
 *
 * How Kahn's Algorithm works:
 *   1. Compute in-degree for each node (number of incoming edges).
 *   2. Enqueue all nodes with in-degree 0 (no prerequisites).
 *   3. Repeatedly dequeue a node, add it to output, and reduce
 *      the in-degree of its neighbours. Enqueue any neighbour
 *      whose in-degree drops to 0.
 *   4. If the output doesn't contain all nodes → cycle detected.
 */
function topologicalSort(dag) {
  // Copy in-degrees so we don't mutate the graph
  const inDeg = new Map();
  for (const id of dag._nodes) {
    inDeg.set(id, dag.inDegreeOf(id));
  }

  // Queue: all nodes with no prerequisites
  const queue = [];
  for (const [id, deg] of inDeg) {
    if (deg === 0) queue.push(id);
  }

  const order = [];

  // BFS
  while (queue.length > 0) {
    // Use shift() for strict FIFO (can sort queue first for deterministic output)
    queue.sort((a, b) => a - b); // stable tie-break by id
    const current = queue.shift();
    order.push(current);

    for (const neighbour of dag.successorsOf(current)) {
      const newDeg = inDeg.get(neighbour) - 1;
      inDeg.set(neighbour, newDeg);
      if (newDeg === 0) queue.push(neighbour);
    }
  }

  const hasCycle = order.length < dag.nodeCount();
  const cycleNodes = hasCycle
    ? [...dag._nodes].filter(id => !order.includes(id))
    : [];

  return { order, hasCycle, cycleNodes };
}

// ─────────────────────────────────────────────
// 4. CYCLE DETECTION — DFS-based
// ─────────────────────────────────────────────

/**
 * Detects all cycles in the DAG using DFS with three-color marking.
 *
 * Returns:
 *   { hasCycle: boolean, cycles: number[][] }
 *   Each inner array is one detected cycle path.
 *
 * Time Complexity:  O(V + E)
 * Space Complexity: O(V)  — call stack + color map
 *
 * Colors:
 *   0 = WHITE (unvisited)
 *   1 = GRAY  (in current DFS path — back-edge = cycle)
 *   2 = BLACK (fully processed)
 */
function detectCycles(dag) {
  const WHITE = 0, GRAY = 1, BLACK = 2;
  const color = new Map();
  const parent = new Map();
  for (const id of dag._nodes) color.set(id, WHITE);

  const cycles = [];

  function dfs(u) {
    color.set(u, GRAY);
    for (const v of dag.successorsOf(u)) {
      if (color.get(v) === GRAY) {
        // Back edge found → cycle; trace it
        const cycle = [v];
        let cur = u;
        while (cur !== v) {
          cycle.unshift(cur);
          cur = parent.get(cur);
          if (cur === undefined) break;
        }
        cycle.unshift(v);
        cycles.push(cycle);
      } else if (color.get(v) === WHITE) {
        parent.set(v, u);
        dfs(v);
      }
    }
    color.set(u, BLACK);
  }

  for (const id of dag._nodes) {
    if (color.get(id) === WHITE) dfs(id);
  }

  return { hasCycle: cycles.length > 0, cycles };
}

// ─────────────────────────────────────────────
// 5. BINARY SEARCH — O(log n)
// ─────────────────────────────────────────────

/**
 * Generic binary search on a sorted array.
 *
 * @param {Array}    arr       — sorted array
 * @param {*}        target    — value to find
 * @param {Function} keyFn     — extracts the comparable key from an element
 * @param {Function} [compareFn] — optional custom comparator(a, b) → number
 *
 * Returns index of match, or -1 if not found.
 *
 * Time Complexity:  O(log n)
 * Space Complexity: O(1)
 */
function binarySearch(arr, target, keyFn, compareFn) {
  const cmp = compareFn || ((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  let lo = 0, hi = arr.length - 1;
  while (lo <= hi) {
    const mid = (lo + hi) >>> 1;
    const c = cmp(keyFn(arr[mid]), target);
    if (c === 0) return mid;
    if (c < 0)   lo = mid + 1;
    else          hi = mid - 1;
  }
  return -1;
}

/**
 * Binary search for tasks by name prefix (case-insensitive).
 * Requires tasks sorted by name (toLowerCase).
 *
 * Returns all matching tasks (range scan after initial binary search).
 *
 * Time Complexity:  O(log n + k)  where k = number of matches
 */
function binarySearchByNamePrefix(sortedTasks, prefix) {
  const p = prefix.toLowerCase();
  if (!p) return sortedTasks.slice();

  // Find any match using binary search
  let lo = 0, hi = sortedTasks.length - 1, found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >>> 1;
    const name = sortedTasks[mid].name.toLowerCase();
    if (name.startsWith(p)) {
      found = mid;
      break;
    }
    if (name < p) lo = mid + 1;
    else           hi = mid - 1;
  }

  if (found === -1) return [];

  // Expand left and right to collect all prefix matches
  let left = found, right = found;
  while (left > 0 && sortedTasks[left - 1].name.toLowerCase().startsWith(p)) left--;
  while (right < sortedTasks.length - 1 && sortedTasks[right + 1].name.toLowerCase().startsWith(p)) right++;

  return sortedTasks.slice(left, right + 1);
}

/**
 * Sort tasks by name (lowercase) for binary search readiness.
 * Time Complexity: O(n log n) — JS built-in sort (Timsort)
 */
function sortTasksByName(tasks) {
  return tasks.slice().sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
}

/**
 * Sort tasks by deadline timestamp for binary search on deadline.
 * Time Complexity: O(n log n)
 */
function sortTasksByDeadline(tasks) {
  return tasks.slice().sort((a, b) => {
    const da = Date.parse(a.deadline || '') || Number.MAX_SAFE_INTEGER;
    const db = Date.parse(b.deadline || '') || Number.MAX_SAFE_INTEGER;
    return da - db;
  });
}

// ─────────────────────────────────────────────
// 6. COMPLEXITY REFERENCE TABLE
// ─────────────────────────────────────────────

const GRAPH_COMPLEXITY = {
  hashmap_build:         'O(n)',
  hashmap_lookup:        'O(1) average',
  dag_build:             'O(V + E)',
  topological_sort:      'O(V + E)',
  cycle_detection:       'O(V + E)',
  binary_search:         'O(log n)',
  binary_search_prefix:  'O(log n + k)',
  sort_for_binary_search:'O(n log n)',
};

// ─────────────────────────────────────────────
// EXPOSE
// ─────────────────────────────────────────────

window.SSP_GRAPH = {
  TaskHashMap,
  TaskDAG,
  topologicalSort,
  detectCycles,
  binarySearch,
  binarySearchByNamePrefix,
  sortTasksByName,
  sortTasksByDeadline,
  GRAPH_COMPLEXITY,
};
