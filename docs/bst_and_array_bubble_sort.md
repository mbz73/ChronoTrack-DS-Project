markdown
# Binary Search Tree & Array/Bubble Sort

## 1. Binary Search Tree — Fast Date Search
- *Purpose:* Quickly find old attendance records by date in History.
- *How it Works:* Dates are arranged in a tree where smaller dates go left and larger dates go right. During search, half of the data is eliminated at each level (O(log n)).
- *Impact:* Specific date data is retrieved very fast instead of scanning all sessions.

## 2. Array & Bubble Sort — Admin Sorting
- *Purpose:* Show top Late Arrivals or top Overtime employees to the Admin.
- *How it Works:* Employee summaries are copied into a fixed Array. Bubble Sort compares adjacent elements and swaps larger values forward until sorted.
- *Impact:* Employees with the highest late arrivals or overtime appear at the top in the Admin Panel.
