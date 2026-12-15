#include <iostream>
#include <fstream>
#include <cstring>
#include <cstdio>

// ============================================================================
// Helper Utilities (No STL containers used)
// ============================================================================

void safeCopy(char* dest, const char* src, int maxLen) {
    if (!dest || maxLen <= 0) return;
    if (!src) {
        dest[0] = '\0';
        return;
    }
    int i = 0;
    while (i < maxLen - 1 && src[i] != '\0') {
        dest[i] = src[i];
        i++;
    }
    dest[i] = '\0';
}

void writeJsonString(std::ofstream& out, const char* str) {
    out << "\"";
    if (str) {
        for (int i = 0; str[i] != '\0'; i++) {
            char c = str[i];
            if (c == '\"') out << "\\\"";
            else if (c == '\\') out << "\\\\";
            else if (c == '\n') out << "\\n";
            else if (c == '\r') out << "\\r";
            else if (c == '\t') out << "\\t";
            else out << c;
        }
    }
    out << "\"";
}

void splitDateTime(const char* input, char* outDate, int dateMax, char* outTime, int timeMax) {
    safeCopy(outDate, "2026-12-08", dateMax);
    safeCopy(outTime, "09:00:00", timeMax);
    if (!input || input[0] == '\0') return;

    const char* spacePos = std::strchr(input, ' ');
    if (spacePos != nullptr) {
        int dateLen = (int)(spacePos - input);
        if (dateLen >= dateMax) dateLen = dateMax - 1;
        for (int i = 0; i < dateLen; i++) outDate[i] = input[i];
        outDate[dateLen] = '\0';
        safeCopy(outTime, spacePos + 1, timeMax);
    } else {
        safeCopy(outDate, input, dateMax);
    }
}

int timeToSeconds(const char* t) {
    if (!t || t[0] == '\0') return -1;
    int h = 0, m = 0, s = 0;
    if (std::sscanf(t, "%d:%d:%d", &h, &m, &s) >= 2) {
        return h * 3600 + m * 60 + s;
    }
    return -1;
}

double computeHoursDiff(const char* start, const char* end) {
    int s1 = timeToSeconds(start);
    int s2 = timeToSeconds(end);
    if (s1 < 0 || s2 < 0 || s2 < s1) return 0.0;
    return (double)(s2 - s1) / 3600.0;
}

// Overtime rule: compares against configurable officeEndSec (default 17:00:00)
double computeOvertimeHours(const char* start, const char* end, int officeEndSec) {
    int s1 = timeToSeconds(start);
    int s2 = timeToSeconds(end);
    if (s1 < 0 || s2 < 0 || s2 <= officeEndSec || s2 < s1) return 0.0;
    int otStart = (s1 > officeEndSec) ? s1 : officeEndSec;
    return (double)(s2 - otStart) / 3600.0;
}

// ============================================================================
// 1. SINGLY LINKED LIST: Sessions per User
// ============================================================================

struct SessionNode {
    char date[16];
    char startTime[16];
    char endTime[16];
    char type[16]; // "Work" or "Break"
    double hours;
    double overtime;
    SessionNode* next;

    SessionNode(const char* d, const char* start, const char* end,
                const char* sessType, double hrs, double ot) {
        safeCopy(date, d, 16);
        safeCopy(startTime, start, 16);
        safeCopy(endTime, end, 16);
        safeCopy(type, sessType, 16);
        hours = hrs;
        overtime = ot;
        next = nullptr;
    }
};

class SessionList {
private:
    SessionNode* head;
    int count;

public:
    SessionList() : head(nullptr), count(0) {}
    ~SessionList() { clear(); }

    void clear() {
        SessionNode* curr = head;
        while (curr != nullptr) {
            SessionNode* temp = curr;
            curr = curr->next;
            delete temp;
        }
        head = nullptr;
        count = 0;
    }

    void addSession(const char* date, const char* start, const char* end,
                    const char* type, double hours, double overtime) {
        SessionNode* newNode = new SessionNode(date, start, end, type, hours, overtime);
        if (head == nullptr) {
            head = newNode;
        } else {
            SessionNode* curr = head;
            while (curr->next != nullptr) curr = curr->next;
            curr->next = newNode;
        }
        count++;
    }

    SessionNode* getLastSessionByDateAndType(const char* date, const char* type) const {
        SessionNode* match = nullptr;
        SessionNode* curr = head;
        while (curr != nullptr) {
            if (std::strcmp(curr->date, date) == 0 && std::strcmp(curr->type, type) == 0) {
                match = curr;
            }
            curr = curr->next;
        }
        if (match == nullptr) {
            curr = head;
            while (curr != nullptr) {
                if (std::strcmp(curr->type, type) == 0) match = curr;
                curr = curr->next;
            }
        }
        return match;
    }

    bool removeLastSession() {
        if (head == nullptr) return false;
        if (head->next == nullptr) {
            delete head;
            head = nullptr;
            count--;
            return true;
        }
        SessionNode* curr = head;
        while (curr->next->next != nullptr) curr = curr->next;
        delete curr->next;
        curr->next = nullptr;
        count--;
        return true;
    }

    SessionNode* getHead() const { return head; }

    void writeJson(std::ofstream& out, int indentSpaces) const {
        out << "[\n";
        SessionNode* curr = head;
        while (curr != nullptr) {
            for (int i = 0; i < indentSpaces + 2; i++) out << " ";
            out << "{ \"date\": ";
            writeJsonString(out, curr->date);
            out << ", \"startTime\": ";
            writeJsonString(out, curr->startTime);
            out << ", \"endTime\": ";
            writeJsonString(out, curr->endTime);
            out << ", \"type\": ";
            writeJsonString(out, curr->type);
            out << ", \"hours\": " << curr->hours;
            out << ", \"overtime\": " << curr->overtime << " }";
            if (curr->next != nullptr) out << ",";
            out << "\n";
            curr = curr->next;
        }
        for (int i = 0; i < indentSpaces; i++) out << " ";
        out << "]";
    }
};

// ============================================================================
// 2. DOUBLY LINKED LIST: Day Navigation Nodes
// ============================================================================

struct DayNode {
    char date[16];
    DayNode* prev;
    DayNode* next;
    DayNode(const char* d) : prev(nullptr), next(nullptr) { safeCopy(date, d, 16); }
};

class DayDoublyLinkedList {
private:
    DayNode* head;
    DayNode* tail;
public:
    DayDoublyLinkedList() : head(nullptr), tail(nullptr) {}
    ~DayDoublyLinkedList() {
        DayNode* curr = head;
        while (curr != nullptr) {
            DayNode* temp = curr;
            curr = curr->next;
            delete temp;
        }
    }
    void addDay(const char* date) {
        DayNode* curr = head;
        while (curr != nullptr) {
            if (std::strcmp(curr->date, date) == 0) return;
            curr = curr->next;
        }
        DayNode* node = new DayNode(date);
        if (!head) head = tail = node;
        else { tail->next = node; node->prev = tail; tail = node; }
    }
};

// ============================================================================
// 3. STACK: Per-User Undo Stack
// ============================================================================

struct ActionNode {
    char username[64];
    char actionType[32];
    char description[128];
    char targetDate[16];
    ActionNode* next;

    ActionNode(const char* user, const char* type, const char* desc, const char* date) {
        safeCopy(username, user, 64);
        safeCopy(actionType, type, 32);
        safeCopy(description, desc, 128);
        safeCopy(targetDate, date, 16);
        next = nullptr;
    }
};

class UndoStack {
private:
    ActionNode* top;

public:
    UndoStack() : top(nullptr) {}
    ~UndoStack() {
        while (top != nullptr) {
            ActionNode* temp = top;
            top = top->next;
            delete temp;
        }
    }

    void push(const char* user, const char* type, const char* desc, const char* date) {
        ActionNode* node = new ActionNode(user, type, desc, date);
        node->next = top;
        top = node;
    }

    void pushBottom(const char* user, const char* type, const char* desc, const char* date) {
        ActionNode* node = new ActionNode(user, type, desc, date);
        if (!top) {
            top = node;
        } else {
            ActionNode* curr = top;
            while (curr->next != nullptr) curr = curr->next;
            curr->next = node;
        }
    }

    bool popForUser(const char* user, char* outType, int typeMax,
                    char* outDesc, int descMax, char* outDate, int dateMax) {
        ActionNode* curr = top;
        ActionNode* prev = nullptr;
        while (curr != nullptr) {
            if (std::strcmp(curr->username, user) == 0) {
                safeCopy(outType, curr->actionType, typeMax);
                safeCopy(outDesc, curr->description, descMax);
                safeCopy(outDate, curr->targetDate, dateMax);
                if (prev == nullptr) top = curr->next;
                else prev->next = curr->next;
                delete curr;
                return true;
            }
            prev = curr;
            curr = curr->next;
        }
        return false;
    }

    void writeJsonForUser(std::ofstream& out, const char* user, int indentSpaces) const {
        out << "[\n";
        // Count matching nodes for trailing comma handling
        int matchCount = 0;
        ActionNode* curr = top;
        while (curr != nullptr) {
            if (std::strcmp(curr->username, user) == 0) matchCount++;
            curr = curr->next;
        }
        int written = 0;
        curr = top;
        while (curr != nullptr) {
            if (std::strcmp(curr->username, user) == 0) {
                for (int i = 0; i < indentSpaces + 2; i++) out << " ";
                out << "{ \"username\": ";
                writeJsonString(out, curr->username);
                out << ", \"actionType\": ";
                writeJsonString(out, curr->actionType);
                out << ", \"description\": ";
                writeJsonString(out, curr->description);
                out << ", \"targetDate\": ";
                writeJsonString(out, curr->targetDate);
                out << " }";
                written++;
                if (written < matchCount) out << ",";
                out << "\n";
            }
            curr = curr->next;
        }
        for (int i = 0; i < indentSpaces; i++) out << " ";
        out << "]";
    }
};

// ============================================================================
// 4. CIRCULAR QUEUE & 5. BST (Manual Structures)
// ============================================================================

class ReportCircularQueue {
private:
    static const int CAPACITY = 5;
    char reportUsers[CAPACITY][64];
    int front, rear, count;
public:
    ReportCircularQueue() : front(0), rear(-1), count(0) {}
    bool enqueue(const char* user) {
        if (count == CAPACITY) return false;
        rear = (rear + 1) % CAPACITY;
        safeCopy(reportUsers[rear], user, 64);
        count++;
        return true;
    }
    bool dequeue(char* outUser, int maxLen) {
        if (count == 0) return false;
        safeCopy(outUser, reportUsers[front], maxLen);
        front = (front + 1) % CAPACITY;
        count--;
        return true;
    }
};

struct BSTSessionEntry {
    char startTime[16];
    char endTime[16];
    char type[16];
    double hours;
    double overtime;
    BSTSessionEntry* next;
    BSTSessionEntry(const char* st, const char* et, const char* tp, double h, double ot) {
        safeCopy(startTime, st, 16);
        safeCopy(endTime, et, 16);
        safeCopy(type, tp, 16);
        hours = h;
        overtime = ot;
        next = nullptr;
    }
};

struct BSTNode {
    char date[16];
    BSTSessionEntry* entries;
    BSTNode* left;
    BSTNode* right;
    BSTNode(const char* d) : entries(nullptr), left(nullptr), right(nullptr) {
        safeCopy(date, d, 16);
    }
    void addEntry(const char* st, const char* et, const char* tp, double h, double ot) {
        BSTSessionEntry* e = new BSTSessionEntry(st, et, tp, h, ot);
        if (!entries) entries = e;
        else {
            BSTSessionEntry* c = entries;
            while (c->next) c = c->next;
            c->next = e;
        }
    }
};

class AttendanceBST {
private:
    BSTNode* root;
    BSTNode* insertRec(BSTNode* n, const char* d, const char* st, const char* et,
                       const char* tp, double h, double ot) {
        if (!n) {
            BSTNode* node = new BSTNode(d);
            if (st && st[0] != '\0') node->addEntry(st, et, tp, h, ot);
            return node;
        }
        int cmp = std::strcmp(d, n->date);
        if (cmp < 0) n->left = insertRec(n->left, d, st, et, tp, h, ot);
        else if (cmp > 0) n->right = insertRec(n->right, d, st, et, tp, h, ot);
        else if (st && st[0] != '\0') n->addEntry(st, et, tp, h, ot);
        return n;
    }
    BSTNode* searchRec(BSTNode* n, const char* d) const {
        if (!n) return nullptr;
        int cmp = std::strcmp(d, n->date);
        if (cmp == 0) return n;
        if (cmp < 0) return searchRec(n->left, d);
        return searchRec(n->right, d);
    }
    void destroy(BSTNode* n) {
        if (!n) return;
        destroy(n->left);
        destroy(n->right);
        BSTSessionEntry* c = n->entries;
        while (c) {
            BSTSessionEntry* t = c;
            c = c->next;
            delete t;
        }
        delete n;
    }
public:
    AttendanceBST() : root(nullptr) {}
    ~AttendanceBST() { destroy(root); }
    void insert(const char* d, const char* st = "", const char* et = "",
                const char* tp = "Work", double h = 0.0, double ot = 0.0) {
        root = insertRec(root, d, st, et, tp, h, ot);
    }
    BSTNode* searchByDate(const char* d) const { return searchRec(root, d); }
};

// ============================================================================
// Multi-User Linked List & 6. Bubble Sort for Admin
// ============================================================================

struct UserNode {
    char username[64];
    bool isPunchedIn;
    bool onBreak;
    double totalHours;
    double overtime;
    double breakHours;
    int lateArrivals;
    SessionList sessions;
    UserNode* next;

    UserNode(const char* name) {
        safeCopy(username, name, 64);
        isPunchedIn = false;
        onBreak = false;
        totalHours = 0.0;
        overtime = 0.0;
        breakHours = 0.0;
        lateArrivals = 0;
        next = nullptr;
    }
};

class UserDirectory {
private:
    UserNode* head;
    int count;

public:
    UserDirectory() : head(nullptr), count(0) {}
    ~UserDirectory() {
        UserNode* curr = head;
        while (curr != nullptr) {
            UserNode* temp = curr;
            curr = curr->next;
            delete temp;
        }
    }

    UserNode* findOrCreate(const char* username) {
        UserNode* curr = head;
        while (curr != nullptr) {
            if (std::strcmp(curr->username, username) == 0) return curr;
            curr = curr->next;
        }
        UserNode* node = new UserNode(username);
        if (!head) {
            head = node;
        } else {
            curr = head;
            while (curr->next != nullptr) curr = curr->next;
            curr->next = node;
        }
        count++;
        return node;
    }

    int getCount() const { return count; }
    UserNode* getHead() const { return head; }

    void writeJson(std::ofstream& out, const UndoStack& undoStack) const {
        out << "{\n";
        UserNode* curr = head;
        while (curr != nullptr) {
            out << "  ";
            writeJsonString(out, curr->username);
            out << ": {\n";
            out << "    \"isPunchedIn\": " << (curr->isPunchedIn ? "true" : "false") << ",\n";
            out << "    \"onBreak\": " << (curr->onBreak ? "true" : "false") << ",\n";
            out << "    \"totalHours\": " << curr->totalHours << ",\n";
            out << "    \"overtime\": " << curr->overtime << ",\n";
            out << "    \"breakHours\": " << curr->breakHours << ",\n";
            out << "    \"lateArrivals\": " << curr->lateArrivals << ",\n";
            out << "    \"sessions\": ";
            curr->sessions.writeJson(out, 4);
            out << ",\n";
            out << "    \"undoStack\": ";
            undoStack.writeJsonForUser(out, curr->username, 4);
            out << "\n  }";
            if (curr->next != nullptr) out << ",";
            out << "\n";
            curr = curr->next;
        }
        out << "}\n";
    }
};

struct UserSortItem {
    char username[64];
    double totalHours;
    double overtime;
    int lateArrivals;
};

void bubbleSortUsers(UserSortItem arr[], int n, bool byOvertime) {
    for (int i = 0; i < n - 1; i++) {
        bool swapped = false;
        for (int j = 0; j < n - i - 1; j++) {
            bool needSwap = byOvertime
                ? (arr[j].overtime < arr[j + 1].overtime)
                : (arr[j].lateArrivals < arr[j + 1].lateArrivals);
            if (needSwap) {
                UserSortItem tmp = arr[j];
                arr[j] = arr[j + 1];
                arr[j + 1] = tmp;
                swapped = true;
            }
        }
        if (!swapped) break;
    }
}

// ============================================================================
// Manual Multi-User JSON Parser
// ============================================================================

bool extractJsonStringField(const char* line, const char* key, char* outVal, int maxLen) {
    char pattern[64];
    std::snprintf(pattern, 64, "\"%s\"", key);
    const char* k = std::strstr(line, pattern);
    if (!k) return false;
    const char* colon = std::strchr(k + std::strlen(pattern), ':');
    if (!colon) return false;
    const char* q1 = std::strchr(colon, '\"');
    if (!q1) return false;
    const char* q2 = std::strchr(q1 + 1, '\"');
    if (!q2) return false;
    int len = (int)(q2 - (q1 + 1));
    if (len >= maxLen) len = maxLen - 1;
    for (int i = 0; i < len; i++) outVal[i] = q1[1 + i];
    outVal[len] = '\0';
    return true;
}

bool extractJsonBoolField(const char* line, const char* key, bool& outVal) {
    char pattern[64];
    std::snprintf(pattern, 64, "\"%s\"", key);
    const char* k = std::strstr(line, pattern);
    if (!k) return false;
    const char* colon = std::strchr(k + std::strlen(pattern), ':');
    if (!colon) return false;
    if (std::strstr(colon, "true") != nullptr) { outVal = true; return true; }
    if (std::strstr(colon, "false") != nullptr) { outVal = false; return true; }
    return false;
}

bool extractJsonDoubleField(const char* line, const char* key, double& outVal) {
    char pattern[64];
    std::snprintf(pattern, 64, "\"%s\"", key);
    const char* k = std::strstr(line, pattern);
    if (!k) return false;
    const char* colon = std::strchr(k + std::strlen(pattern), ':');
    if (!colon) return false;
    return std::sscanf(colon + 1, "%lf", &outVal) == 1;
}

bool extractJsonIntField(const char* line, const char* key, int& outVal) {
    char pattern[64];
    std::snprintf(pattern, 64, "\"%s\"", key);
    const char* k = std::strstr(line, pattern);
    if (!k) return false;
    const char* colon = std::strchr(k + std::strlen(pattern), ':');
    if (!colon) return false;
    return std::sscanf(colon + 1, "%d", &outVal) == 1;
}

void loadMultiUserJson(const char* path, UserDirectory& users, UndoStack& undoStack) {
    std::ifstream in(path);
    if (!in.is_open()) return;

    char line[512];
    UserNode* currentUser = nullptr;
    int section = 0; // 1 = sessions, 2 = undoStack

    while (in.getline(line, 512)) {
        // Detect top-level user key: `  "username": {`
        if (line[0] == ' ' && line[1] == ' ' && line[2] == '\"') {
            const char* q2 = std::strchr(line + 3, '\"');
            const char* brace = std::strchr(line, '{');
            if (q2 && brace && q2 < brace) {
                char uname[64];
                int len = (int)(q2 - (line + 3));
                if (len > 0 && len < 64) {
                    for (int i = 0; i < len; i++) uname[i] = line[3 + i];
                    uname[len] = '\0';
                    currentUser = users.findOrCreate(uname);
                    section = 0;
                    continue;
                }
            }
        }

        if (!currentUser) continue;

        extractJsonBoolField(line, "isPunchedIn", currentUser->isPunchedIn);
        extractJsonBoolField(line, "onBreak", currentUser->onBreak);
        extractJsonDoubleField(line, "totalHours", currentUser->totalHours);
        extractJsonDoubleField(line, "overtime", currentUser->overtime);
        extractJsonDoubleField(line, "breakHours", currentUser->breakHours);
        extractJsonIntField(line, "lateArrivals", currentUser->lateArrivals);

        if (std::strstr(line, "\"sessions\":")) { section = 1; continue; }
        if (std::strstr(line, "\"undoStack\":")) { section = 2; continue; }

        if (section == 1 && std::strstr(line, "\"startTime\":")) {
            char d[16] = "2026-12-08", st[16] = "", et[16] = "", tp[16] = "Work";
            double hrs = 0.0, ot = 0.0;
            extractJsonStringField(line, "date", d, 16);
            extractJsonStringField(line, "startTime", st, 16);
            extractJsonStringField(line, "endTime", et, 16);
            extractJsonStringField(line, "type", tp, 16);
            extractJsonDoubleField(line, "hours", hrs);
            extractJsonDoubleField(line, "overtime", ot);
            currentUser->sessions.addSession(d, st, et, tp, hrs, ot);
        } else if (section == 2 && std::strstr(line, "\"actionType\":")) {
            char actType[32] = "", actDesc[128] = "", actDate[16] = "";
            extractJsonStringField(line, "actionType", actType, 32);
            extractJsonStringField(line, "description", actDesc, 128);
            extractJsonStringField(line, "targetDate", actDate, 16);
            if (actType[0] != '\0') {
                undoStack.pushBottom(currentUser->username, actType, actDesc, actDate);
            }
        }
    }
    in.close();
}

void loadCompanyConfig(const char* path, int& officeStartSec, int& officeEndSec, int& breakMins) {
    officeStartSec = 9 * 3600;  // Default 09:00
    officeEndSec = 17 * 3600;   // Default 17:00
    breakMins = 60;             // Default 60 mins

    std::ifstream in(path);
    if (!in.is_open()) return;

    char line[512];
    char startStr[16] = "", endStr[16] = "";
    int bm = 60;
    while (in.getline(line, 512)) {
        if (extractJsonStringField(line, "office_start", startStr, 16)) {
            int s = timeToSeconds(startStr);
            if (s >= 0) officeStartSec = s;
        }
        if (extractJsonStringField(line, "office_end", endStr, 16)) {
            int s = timeToSeconds(endStr);
            if (s >= 0) officeEndSec = s;
        }
        if (extractJsonIntField(line, "break_mins", bm) && bm >= 0) {
            breakMins = bm;
        }
    }
    in.close();
}

// ============================================================================
// MAIN: Multi-User CLI Backend
// ============================================================================

int main(int argc, char* argv[]) {
    const char* jsonPath = "data.json";
    const char* configPath = "config.json";
    int officeStartSec = 9 * 3600, officeEndSec = 17 * 3600, standardBreakMins = 60;
    loadCompanyConfig(configPath, officeStartSec, officeEndSec, standardBreakMins);

    UserDirectory users;
    UndoStack undoStack;
    DayDoublyLinkedList dayNav;
    AttendanceBST bst;
    ReportCircularQueue reportQueue;

    loadMultiUserJson(jsonPath, users, undoStack);

    if (argc >= 2) {
        const char* cmd = argv[1];

        if (std::strcmp(cmd, "punch_in") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            const char* ts = (argc >= 4) ? argv[3] : "2026-12-08 09:00:00";
            char date[16], time[16];
            splitDateTime(ts, date, 16, time, 16);

            UserNode* u = users.findOrCreate(username);
            u->sessions.addSession(date, time, "", "Work", 0.0, 0.0);
            u->isPunchedIn = true;
            u->onBreak = false;

            // Late arrival if after configured office_start
            bool isLate = (timeToSeconds(time) > officeStartSec);
            if (isLate) u->lateArrivals++;

            dayNav.addDay(date);
            bst.insert(date);

            char desc[128];
            std::snprintf(desc, 128, isLate ? "LATE|%s" : "ONTIME|%s", time);
            undoStack.push(username, "PUNCH_IN", desc, date);

            std::cout << "OK: " << username << " punched in at " << ts << "\n";
        }
        else if (std::strcmp(cmd, "punch_out") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            const char* ts = (argc >= 4) ? argv[3] : "2026-12-08 17:00:00";
            char date[16], time[16];
            splitDateTime(ts, date, 16, time, 16);

            UserNode* u = users.findOrCreate(username);
            SessionNode* lastWork = u->sessions.getLastSessionByDateAndType(date, "Work");
            double dur = 0.0, ot = 0.0;
            if (lastWork != nullptr) {
                safeCopy(lastWork->endTime, time, 16);
                dur = computeHoursDiff(lastWork->startTime, lastWork->endTime);
                ot = computeOvertimeHours(lastWork->startTime, lastWork->endTime, officeEndSec);
                lastWork->hours = dur;
                lastWork->overtime = ot;
                u->totalHours += dur;
                u->overtime += ot;
            }
            u->isPunchedIn = false;
            u->onBreak = false;

            char desc[128];
            std::snprintf(desc, 128, "Punched out at %s", time);
            undoStack.push(username, "PUNCH_OUT", desc, date);

            std::cout << "OK: " << username << " punched out (" << dur
                      << "h, overtime " << ot << "h)\n";
        }
        else if (std::strcmp(cmd, "start_break") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            const char* ts = (argc >= 4) ? argv[3] : "2026-12-08 13:00:00";
            char date[16], time[16];
            splitDateTime(ts, date, 16, time, 16);

            UserNode* u = users.findOrCreate(username);
            u->sessions.addSession(date, time, "", "Break", 0.0, 0.0);
            u->onBreak = true;
            undoStack.push(username, "START_BREAK", time, date);
            std::cout << "OK: " << username << " started break at " << time << "\n";
        }
        else if (std::strcmp(cmd, "end_break") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            const char* ts = (argc >= 4) ? argv[3] : "2026-12-08 13:30:00";
            char date[16], time[16];
            splitDateTime(ts, date, 16, time, 16);

            UserNode* u = users.findOrCreate(username);
            SessionNode* lastBrk = u->sessions.getLastSessionByDateAndType(date, "Break");
            if (lastBrk != nullptr) {
                safeCopy(lastBrk->endTime, time, 16);
                lastBrk->hours = computeHoursDiff(lastBrk->startTime, lastBrk->endTime);
                u->breakHours += lastBrk->hours;
            }
            u->onBreak = false;
            undoStack.push(username, "END_BREAK", time, date);
            std::cout << "OK: " << username << " ended break at " << time << "\n";
        }
        else if (std::strcmp(cmd, "undo") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            UserNode* u = users.findOrCreate(username);
            char actType[32], actDesc[128], actDate[16];

            if (undoStack.popForUser(username, actType, 32, actDesc, 128, actDate, 16)) {
                if (std::strcmp(actType, "PUNCH_IN") == 0) {
                    u->sessions.removeLastSession();
                    u->isPunchedIn = false;
                    if (std::strncmp(actDesc, "LATE|", 5) == 0 && u->lateArrivals > 0) {
                        u->lateArrivals--;
                    }
                } else if (std::strcmp(actType, "PUNCH_OUT") == 0) {
                    SessionNode* lastWork = u->sessions.getLastSessionByDateAndType(actDate, "Work");
                    if (lastWork) {
                        u->totalHours = (u->totalHours >= lastWork->hours) ? (u->totalHours - lastWork->hours) : 0.0;
                        u->overtime = (u->overtime >= lastWork->overtime) ? (u->overtime - lastWork->overtime) : 0.0;
                        lastWork->endTime[0] = '\0';
                        lastWork->hours = 0.0;
                        lastWork->overtime = 0.0;
                    }
                    u->isPunchedIn = true;
                } else if (std::strcmp(actType, "START_BREAK") == 0) {
                    u->sessions.removeLastSession();
                    u->onBreak = false;
                } else if (std::strcmp(actType, "END_BREAK") == 0) {
                    SessionNode* lastBrk = u->sessions.getLastSessionByDateAndType(actDate, "Break");
                    if (lastBrk) {
                        u->breakHours = (u->breakHours >= lastBrk->hours) ? (u->breakHours - lastBrk->hours) : 0.0;
                        lastBrk->endTime[0] = '\0';
                        lastBrk->hours = 0.0;
                    }
                    u->onBreak = true;
                }
                std::cout << "OK: Undid " << actType << " for " << username << "\n";
            } else {
                std::cout << "INFO: No actions to undo for " << username << "\n";
            }
        }
        else if (std::strcmp(cmd, "sort_late") == 0 || std::strcmp(cmd, "sort_overtime") == 0) {
            bool byOvertime = (std::strcmp(cmd, "sort_overtime") == 0);
            int n = users.getCount();
            if (n > 0) {
                UserSortItem* arr = new UserSortItem[n];
                UserNode* curr = users.getHead();
                for (int i = 0; i < n && curr != nullptr; i++, curr = curr->next) {
                    safeCopy(arr[i].username, curr->username, 64);
                    arr[i].totalHours = curr->totalHours;
                    arr[i].overtime = curr->overtime;
                    arr[i].lateArrivals = curr->lateArrivals;
                }
                bubbleSortUsers(arr, n, byOvertime);
                std::cout << (byOvertime ? "Sorted by Overtime:\n" : "Sorted by Late Arrivals:\n");
                for (int i = 0; i < n; i++) {
                    std::cout << arr[i].username
                              << " | Total: " << arr[i].totalHours << "h"
                              << " | Overtime: " << arr[i].overtime << "h"
                              << " | Late: " << arr[i].lateArrivals << "\n";
                }
                delete[] arr;
            } else {
                std::cout << "No users recorded yet.\n";
            }
        }
        else if (std::strcmp(cmd, "search_date") == 0) {
            const char* targetDate = (argc >= 3) ? argv[2] : "2026-12-08";
            const char* username = (argc >= 4) ? argv[3] : "Elara Vance";
            UserNode* u = users.findOrCreate(username);

            // Populate BST from user's Singly Linked List sessions
            SessionNode* s = u->sessions.getHead();
            while (s != nullptr) {
                bst.insert(s->date, s->startTime, s->endTime, s->type, s->hours, s->overtime);
                s = s->next;
            }

            BSTNode* found = bst.searchByDate(targetDate);
            std::cout << "[";
            if (found != nullptr) {
                BSTSessionEntry* e = found->entries;
                while (e != nullptr) {
                    std::cout << "{\"date\":\"" << found->date
                              << "\",\"startTime\":\"" << e->startTime
                              << "\",\"endTime\":\"" << e->endTime
                              << "\",\"type\":\"" << e->type
                              << "\",\"hours\":" << e->hours
                              << ",\"overtime\":" << e->overtime << "}";
                    if (e->next != nullptr) std::cout << ",";
                    e = e->next;
                }
            }
            std::cout << "]\n";
            return 0;
        }
        else if (std::strcmp(cmd, "get_weekly_data") == 0) {
            const char* username = (argc >= 3) ? argv[2] : "Elara Vance";
            reportQueue.enqueue(username);
            char reqUser[64] = "";
            reportQueue.dequeue(reqUser, 64);

            UserNode* u = users.findOrCreate(reqUser);
            std::cout << "{\"username\":\"" << u->username
                      << "\",\"totalHours\":" << u->totalHours
                      << ",\"overtime\":" << u->overtime
                      << ",\"lateArrivals\":" << u->lateArrivals
                      << ",\"sessions\":[";
            SessionNode* s = u->sessions.getHead();
            while (s != nullptr) {
                std::cout << "{\"date\":\"" << s->date
                          << "\",\"startTime\":\"" << s->startTime
                          << "\",\"endTime\":\"" << s->endTime
                          << "\",\"type\":\"" << s->type
                          << "\",\"hours\":" << s->hours
                          << ",\"overtime\":" << s->overtime << "}";
                if (s->next != nullptr) std::cout << ",";
                s = s->next;
            }
            std::cout << "]}\n";
            return 0;
        }
    }

    std::ofstream out(jsonPath);
    if (!out.is_open()) {
        std::cerr << "Error: Could not write data.json\n";
        return 1;
    }
    users.writeJson(out, undoStack);
    out.close();
    return 0;
}
