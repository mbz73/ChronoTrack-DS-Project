markdown
# Singly Linked List — Users & Daily Sessions

## Purpose
- Store each user and their multiple daily Punch In / Break sessions.
- Keep a separate record for every registered employee (Multi-User Isolation).

## How It Works
- Each record is a Node containing data and a pointer to the next node.
- New sessions are appended at the end of the list.
- On Punch Out, the latest open session is updated.
- On Undo, the last node is removed.
- Users are stored in their own linked structure; when a user logs in, only their node data is read and sent to the GUI.

## Project Impact
- Unlimited sessions are stored using dynamic memory without fixed array limits.
- Every employee's data stays separate, preventing any data leak.
