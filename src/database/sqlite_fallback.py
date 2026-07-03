import os
import json
import sqlite3
from pathlib import Path

def ensure_tables(conn):
    cursor = conn.cursor()
    cursor.execute("PRAGMA foreign_keys = ON;")
    
    # Create teachers table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teachers (
        teacher_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        name TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Create students table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        student_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        face_embedding TEXT,
        voice_embedding TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    # Create subjects table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subjects (
        subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id INTEGER NOT NULL,
        subject_code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        section TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(teacher_id) REFERENCES teachers(teacher_id) ON DELETE CASCADE
    )
    """)
    
    # Create subject_students table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subject_students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(subject_id, student_id),
        FOREIGN KEY(subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE,
        FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
    )
    """)
    
    # Create attendance_logs table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        timestamp TEXT NOT NULL,
        is_present INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(subject_id) REFERENCES subjects(subject_id) ON DELETE CASCADE,
        FOREIGN KEY(student_id) REFERENCES students(student_id) ON DELETE CASCADE
    )
    """)
    
    conn.commit()

class SQLiteSupabaseClient:
    def __init__(self, db_path="snapclass.db"):
        self.db_path = db_path
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        ensure_tables(conn)
        conn.close()

    def table(self, table_name):
        return QueryBuilder(self.db_path, table_name)


class QueryBuilder:
    def __init__(self, db_path, table_name):
        self.db_path = db_path
        self.table_name = table_name
        self.select_fields = "*"
        self.conditions = []  # list of (field, value)
        self.is_delete = False
        self.insert_data = None

    def select(self, fields="*"):
        self.select_fields = fields
        return self

    def eq(self, field, value):
        self.conditions.append((field, value))
        return self

    def delete(self):
        self.is_delete = True
        return self

    def insert(self, data):
        self.insert_data = data
        return self

    def execute(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        ensure_tables(conn)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            if self.insert_data is not None:
                # Handle insert
                rows_to_insert = []
                if isinstance(self.insert_data, list):
                    rows_to_insert = self.insert_data
                else:
                    rows_to_insert = [self.insert_data]
                
                inserted_rows = []
                for row in rows_to_insert:
                    # Convert list embedding to JSON string if present
                    prepared_row = {}
                    for k, v in row.items():
                        if k in ('face_embedding', 'voice_embedding') and v is not None:
                            prepared_row[k] = json.dumps(v)
                        else:
                            prepared_row[k] = v
                    
                    fields = list(prepared_row.keys())
                    placeholders = ", ".join(["?"] * len(fields))
                    sql = f"INSERT INTO {self.table_name} ({', '.join(fields)}) VALUES ({placeholders})"
                    cursor.execute(sql, list(prepared_row.values()))
                    row_id = cursor.lastrowid
                    
                    # Fetch inserted row to return
                    pk_name = "teacher_id" if self.table_name == "teachers" else \
                              "student_id" if self.table_name == "students" else \
                              "subject_id" if self.table_name == "subjects" else "id"
                    
                    cursor.execute(f"SELECT * FROM {self.table_name} WHERE {pk_name} = ?", (row_id,))
                    inserted_row = dict(cursor.fetchone())
                    # Deserialize embeddings back to lists
                    for emb_col in ('face_embedding', 'voice_embedding'):
                        if emb_col in inserted_row and inserted_row[emb_col]:
                            inserted_row[emb_col] = json.loads(inserted_row[emb_col])
                    inserted_rows.append(inserted_row)
                
                conn.commit()
                return SupabaseResponse(inserted_rows)
                
            elif self.is_delete:
                # Handle delete
                where_clause = ""
                params = []
                if self.conditions:
                    where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in self.conditions])
                    params = [c[1] for c in self.conditions]
                sql = f"DELETE FROM {self.table_name} {where_clause}"
                cursor.execute(sql, params)
                conn.commit()
                return SupabaseResponse([])
                
            else:
                # Handle select
                # Relational queries parsing
                if self.table_name == "subjects" and "subject_students(count)" in self.select_fields:
                    where_clause = ""
                    params = []
                    if self.conditions:
                        where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in self.conditions])
                        params = [c[1] for c in self.conditions]
                    
                    cursor.execute(f"SELECT * FROM subjects {where_clause}", params)
                    subjects = [dict(r) for r in cursor.fetchall()]
                    
                    for sub in subjects:
                        sub_id = sub['subject_id']
                        # count students
                        cursor.execute("SELECT COUNT(*) FROM subject_students WHERE subject_id = ?", (sub_id,))
                        count_val = cursor.fetchone()[0]
                        sub['subject_students'] = [{"count": count_val}]
                        
                        # get attendance logs timestamp
                        cursor.execute("SELECT timestamp FROM attendance_logs WHERE subject_id = ?", (sub_id,))
                        sub['attendance_logs'] = [{"timestamp": r[0]} for r in cursor.fetchall()]
                    
                    return SupabaseResponse(subjects)
                    
                elif self.table_name == "subject_students" and "subjects(*)" in self.select_fields:
                    where_clause = ""
                    params = []
                    if self.conditions:
                        where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in self.conditions])
                        params = [c[1] for c in self.conditions]
                    
                    cursor.execute(f"SELECT * FROM subject_students {where_clause}", params)
                    enrollments = [dict(r) for r in cursor.fetchall()]
                    
                    for enr in enrollments:
                        sub_id = enr['subject_id']
                        cursor.execute("SELECT * FROM subjects WHERE subject_id = ?", (sub_id,))
                        sub_row = cursor.fetchone()
                        enr['subjects'] = dict(sub_row) if sub_row else None
                    
                    return SupabaseResponse(enrollments)
                    
                elif self.table_name == "attendance_logs" and "subjects(*)" in self.select_fields:
                    where_clause = ""
                    params = []
                    if self.conditions:
                        clean_conds = []
                        for field, val in self.conditions:
                            clean_field = field.split('.')[-1]
                            clean_conds.append((clean_field, val))
                        where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in clean_conds])
                        params = [c[1] for c in clean_conds]
                    
                    cursor.execute(f"SELECT * FROM attendance_logs {where_clause}", params)
                    logs = [dict(r) for r in cursor.fetchall()]
                    
                    for log in logs:
                        sub_id = log['subject_id']
                        cursor.execute("SELECT * FROM subjects WHERE subject_id = ?", (sub_id,))
                        sub_row = cursor.fetchone()
                        log['subjects'] = dict(sub_row) if sub_row else None
                        log['is_present'] = bool(log['is_present'])
                    
                    return SupabaseResponse(logs)
                    
                elif self.table_name == "attendance_logs" and "subjects!inner(*)" in self.select_fields:
                    teacher_id = None
                    for field, val in self.conditions:
                        if field == "subjects.teacher_id":
                            teacher_id = val
                    
                    sql = """
                    SELECT al.*, s.name as sub_name, s.subject_code as sub_code, s.section as sub_section, s.teacher_id as sub_teacher_id
                    FROM attendance_logs al
                    JOIN subjects s ON al.subject_id = s.subject_id
                    WHERE s.teacher_id = ?
                    """
                    cursor.execute(sql, (teacher_id,))
                    joined_rows = cursor.fetchall()
                    
                    logs = []
                    for row in joined_rows:
                        d = dict(row)
                        d['subjects'] = {
                            "subject_id": d['subject_id'],
                            "name": d['sub_name'],
                            "subject_code": d['sub_code'],
                            "section": d['sub_section'],
                            "teacher_id": d['sub_teacher_id']
                        }
                        for k in ('sub_name', 'sub_code', 'sub_section', 'sub_teacher_id'):
                            d.pop(k, None)
                        d['is_present'] = bool(d['is_present'])
                        logs.append(d)
                    
                    return SupabaseResponse(logs)
                    
                elif self.table_name == "subject_students" and "students(*)" in self.select_fields:
                    where_clause = ""
                    params = []
                    if self.conditions:
                        where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in self.conditions])
                        params = [c[1] for c in self.conditions]
                    
                    cursor.execute(f"SELECT * FROM subject_students {where_clause}", params)
                    enrollments = [dict(r) for r in cursor.fetchall()]
                    
                    for enr in enrollments:
                        stud_id = enr['student_id']
                        cursor.execute("SELECT * FROM students WHERE student_id = ?", (stud_id,))
                        stud_row = cursor.fetchone()
                        if stud_row:
                            stud_dict = dict(stud_row)
                            for emb_col in ('face_embedding', 'voice_embedding'):
                                if emb_col in stud_dict and stud_dict[emb_col]:
                                    stud_dict[emb_col] = json.loads(stud_dict[emb_col])
                            enr['students'] = stud_dict
                        else:
                            enr['students'] = None
                    
                    return SupabaseResponse(enrollments)
                
                else:
                    # Standard select
                    where_clause = ""
                    params = []
                    if self.conditions:
                        where_clause = " WHERE " + " AND ".join([f"{c[0]} = ?" for c in self.conditions])
                        params = [c[1] for c in self.conditions]
                    
                    cursor.execute(f"SELECT * FROM {self.table_name} {where_clause}", params)
                    rows = [dict(r) for r in cursor.fetchall()]
                    
                    # Deserialize embeddings for students
                    if self.table_name == "students":
                        for row in rows:
                            for emb_col in ('face_embedding', 'voice_embedding'):
                                if emb_col in row and row[emb_col]:
                                    row[emb_col] = json.loads(row[emb_col])
                    
                    return SupabaseResponse(rows)
                    
        finally:
            conn.close()


class SupabaseResponse:
    def __init__(self, data):
        self.data = data
