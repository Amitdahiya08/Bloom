/** Dev-only: the NeetCode 150 Easy and Medium problems (titles, slugs, difficulty, category; no statements). */
import { leetcodeUrl, type DsaProblem } from "./api.ts";

const RAW: [string, string[]][] = [
  ["Arrays & Hashing", ["contains-duplicate|Contains Duplicate|E", "valid-anagram|Valid Anagram|E", "two-sum|Two Sum|E", "group-anagrams|Group Anagrams|M", "top-k-frequent-elements|Top K Frequent Elements|M", "encode-and-decode-strings|Encode and Decode Strings|M", "product-of-array-except-self|Product of Array Except Self|M", "valid-sudoku|Valid Sudoku|M", "longest-consecutive-sequence|Longest Consecutive Sequence|M"]],
  ["Two Pointers", ["valid-palindrome|Valid Palindrome|E", "two-sum-ii-input-array-is-sorted|Two Sum II - Input Array Is Sorted|M", "3sum|3Sum|M", "container-with-most-water|Container With Most Water|M"]],
  ["Sliding Window", ["best-time-to-buy-and-sell-stock|Best Time to Buy and Sell Stock|E", "longest-substring-without-repeating-characters|Longest Substring Without Repeating Characters|M", "longest-repeating-character-replacement|Longest Repeating Character Replacement|M", "permutation-in-string|Permutation in String|M"]],
  ["Stack", ["valid-parentheses|Valid Parentheses|E", "min-stack|Min Stack|M", "evaluate-reverse-polish-notation|Evaluate Reverse Polish Notation|M", "generate-parentheses|Generate Parentheses|M", "daily-temperatures|Daily Temperatures|M", "car-fleet|Car Fleet|M"]],
  ["Binary Search", ["binary-search|Binary Search|E", "search-a-2d-matrix|Search a 2D Matrix|M", "koko-eating-bananas|Koko Eating Bananas|M", "find-minimum-in-rotated-sorted-array|Find Minimum in Rotated Sorted Array|M", "search-in-rotated-sorted-array|Search in Rotated Sorted Array|M", "time-based-key-value-store|Time Based Key-Value Store|M"]],
  ["Linked List", ["reverse-linked-list|Reverse Linked List|E", "merge-two-sorted-lists|Merge Two Sorted Lists|E", "linked-list-cycle|Linked List Cycle|E", "reorder-list|Reorder List|M", "remove-nth-node-from-end-of-list|Remove Nth Node From End of List|M", "copy-list-with-random-pointer|Copy List with Random Pointer|M", "add-two-numbers|Add Two Numbers|M", "find-the-duplicate-number|Find the Duplicate Number|M", "lru-cache|LRU Cache|M"]],
  ["Trees", ["invert-binary-tree|Invert Binary Tree|E", "maximum-depth-of-binary-tree|Maximum Depth of Binary Tree|E", "diameter-of-binary-tree|Diameter of Binary Tree|E", "balanced-binary-tree|Balanced Binary Tree|E", "same-tree|Same Tree|E", "subtree-of-another-tree|Subtree of Another Tree|E", "lowest-common-ancestor-of-a-binary-search-tree|Lowest Common Ancestor of a Binary Search Tree|M", "binary-tree-level-order-traversal|Binary Tree Level Order Traversal|M", "binary-tree-right-side-view|Binary Tree Right Side View|M", "count-good-nodes-in-binary-tree|Count Good Nodes in Binary Tree|M", "validate-binary-search-tree|Validate Binary Search Tree|M", "kth-smallest-element-in-a-bst|Kth Smallest Element in a BST|M", "construct-binary-tree-from-preorder-and-inorder-traversal|Construct Binary Tree from Preorder and Inorder Traversal|M"]],
  ["Tries", ["implement-trie-prefix-tree|Implement Trie (Prefix Tree)|M", "design-add-and-search-words-data-structure|Design Add and Search Words Data Structure|M"]],
  ["Heap / Priority Queue", ["kth-largest-element-in-a-stream|Kth Largest Element in a Stream|E", "last-stone-weight|Last Stone Weight|E", "k-closest-points-to-origin|K Closest Points to Origin|M", "kth-largest-element-in-an-array|Kth Largest Element in an Array|M", "task-scheduler|Task Scheduler|M", "design-twitter|Design Twitter|M"]],
  ["Backtracking", ["subsets|Subsets|M", "combination-sum|Combination Sum|M", "combination-sum-ii|Combination Sum II|M", "permutations|Permutations|M", "subsets-ii|Subsets II|M", "word-search|Word Search|M", "palindrome-partitioning|Palindrome Partitioning|M", "letter-combinations-of-a-phone-number|Letter Combinations of a Phone Number|M"]],
  ["Greedy", ["maximum-subarray|Maximum Subarray|M", "jump-game|Jump Game|M", "jump-game-ii|Jump Game II|M", "gas-station|Gas Station|M", "hand-of-straights|Hand of Straights|M", "merge-triplets-to-form-target-triplet|Merge Triplets to Form Target Triplet|M", "partition-labels|Partition Labels|M", "valid-parenthesis-string|Valid Parenthesis String|M"]],
  ["Intervals", ["insert-interval|Insert Interval|M", "merge-intervals|Merge Intervals|M", "non-overlapping-intervals|Non-overlapping Intervals|M", "meeting-rooms|Meeting Rooms|E", "meeting-rooms-ii|Meeting Rooms II|M"]],
  ["Math & Geometry", ["rotate-image|Rotate Image|M", "spiral-matrix|Spiral Matrix|M", "set-matrix-zeroes|Set Matrix Zeroes|M", "happy-number|Happy Number|E", "plus-one|Plus One|E", "powx-n|Pow(x, n)|M", "multiply-strings|Multiply Strings|M", "detect-squares|Detect Squares|M"]],
  ["Bit Manipulation", ["single-number|Single Number|E", "number-of-1-bits|Number of 1 Bits|E", "counting-bits|Counting Bits|E", "reverse-bits|Reverse Bits|E", "missing-number|Missing Number|E", "sum-of-two-integers|Sum of Two Integers|M", "reverse-integer|Reverse Integer|M"]],
];

export const DSA_PROBLEMS: Omit<DsaProblem, "solved_at">[] = RAW.flatMap(([category, rows]) => rows.map((r) => r.split("|") as [string, string, string]).map(([slug, title, d]) => ({ slug, title, category, difficulty: d === "E" ? ("Easy" as const) : ("Medium" as const), order: 0, url: leetcodeUrl(slug) }))).map((p, i) => ({ ...p, order: i + 1 }));

export const DSA_NOTES = [
  "hash set, return early on a repeat",
  "count chars in one dict, compare",
  "value to index map, one pass",
  "sorted-chars key in a defaultdict",
  "bucket sort by frequency",
  "two pointers from both ends",
  "shrink the window when a char repeats",
  "stack of open brackets",
  "binary search on the answer",
  "slow and fast pointers",
];
