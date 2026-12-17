-- YurtTakip | 17.12.2026 | PostgreSQL
-- Yalnızca örnek veriler. Parolalar devre dışıdır. Fotoğraf dosyaları dahil değildir.
BEGIN;
CREATE SCHEMA yurttakip_demo;
SET LOCAL search_path TO yurttakip_demo;
SET LOCAL standard_conforming_strings TO on;
CREATE TABLE maintenance_skills (
	id SERIAL NOT NULL,
	name VARCHAR(80) NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (name)
);
INSERT INTO maintenance_skills (id, name) VALUES (1, 'Elektrik');
ALTER SEQUENCE maintenance_skills_id_seq RESTART WITH 2;

CREATE TABLE rooms (
	id SERIAL NOT NULL,
	building VARCHAR(80) NOT NULL,
	number VARCHAR(20) NOT NULL,
	floor INTEGER NOT NULL,
	capacity INTEGER NOT NULL,
	is_active BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT ck_rooms_capacity_positive CHECK (capacity > 0),
	CONSTRAINT uq_rooms_building_number UNIQUE (building, number)
);
INSERT INTO rooms (id, building, number, floor, capacity, is_active) VALUES (1, 'QA 010c7d5', '101', 0, 1, true);
INSERT INTO rooms (id, building, number, floor, capacity, is_active) VALUES (2, 'A Blok', '203', 2, 3, true);
INSERT INTO rooms (id, building, number, floor, capacity, is_active) VALUES (3, 'A blok', '110', 1, 3, true);
ALTER SEQUENCE rooms_id_seq RESTART WITH 4;

CREATE TABLE users (
	id SERIAL NOT NULL,
	name VARCHAR(100) NOT NULL,
	email VARCHAR(255) NOT NULL,
	password_hash VARCHAR(255) NOT NULL,
	role VARCHAR(20) NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	CONSTRAINT ck_users_role CHECK (role IN ('student', 'technician', 'manager'))
);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_role ON users (role);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (1, 'YurtTakip', 'manager1@example.test', '!', 'manager', '2026-12-16 13:09:00.957851'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (2, 'QA Student 010c7d5', 'qa-010c7d5@example.test', '!', 'student', '2026-12-16 13:29:17.047047'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (3, 'QA Tech 010c7d5', 'tech-010c7d5@example.test', '!', 'technician', '2026-12-16 13:30:37.679428'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (4, 'QA Upload 010c7d5', 'upload-010c7d5@example.test', '!', 'student', '2026-12-16 13:31:22.366543'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (5, 'QA Alt 010c7d5', 'qa-alt-010c7d5@example.test', '!', 'technician', '2026-12-16 13:32:25.358195'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (6, 'Deniz Öğrenci', 'ogrenci.demo26@example.test', '!', 'student', '2026-12-16 14:37:59.131834'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (7, 'Ece Teknisyen', 'teknisyen.demo26@example.test', '!', 'technician', '2026-12-16 14:39:29.424929'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (8, 'Demo Yönetici', 'yonetici.demo26@example.test', '!', 'manager', '2026-12-16 15:53:10.188218'::timestamp);
INSERT INTO users (id, name, email, password_hash, role, created_at) VALUES (9, 'ahmet ali', 'student9@example.test', '!', 'student', '2026-12-17 08:02:17.060507'::timestamp);
ALTER SEQUENCE users_id_seq RESTART WITH 10;

CREATE TABLE issues (
	id SERIAL NOT NULL,
	student_id INTEGER NOT NULL,
	room_id INTEGER NOT NULL,
	technician_id INTEGER,
	title VARCHAR(120) NOT NULL,
	description TEXT NOT NULL,
	photo_filename VARCHAR(255),
	status VARCHAR(20) NOT NULL,
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	closed_at TIMESTAMP WITHOUT TIME ZONE,
	resolution_minutes INTEGER,
	PRIMARY KEY (id),
	CONSTRAINT ck_issues_status CHECK (status IN ('open', 'assigned', 'in_progress', 'closed')),
	CONSTRAINT ck_issue_resolution_nonnegative CHECK (resolution_minutes IS NULL OR resolution_minutes >= 0),
	FOREIGN KEY(student_id) REFERENCES users (id) ON DELETE RESTRICT,
	FOREIGN KEY(room_id) REFERENCES rooms (id) ON DELETE RESTRICT,
	FOREIGN KEY(technician_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX ix_issues_created_at ON issues (created_at);
CREATE INDEX ix_issues_room_id ON issues (room_id);
CREATE INDEX ix_issues_status ON issues (status);
CREATE INDEX ix_issues_status_created_at ON issues (status, created_at);
CREATE INDEX ix_issues_student_id ON issues (student_id);
CREATE INDEX ix_issues_technician_id ON issues (technician_id);
INSERT INTO issues (id, student_id, room_id, technician_id, title, description, photo_filename, status, created_at, updated_at, closed_at, resolution_minutes) VALUES (1, 4, 1, 3, 'QA 010c7d5 Electrical check updated', 'QA test only - lamp in test room', '7c3fa469183846349832a1d19b836fa6.png', 'closed', '2026-12-16 13:31:45.021962'::timestamp, '2026-12-16 13:33:26.534325'::timestamp, '2026-12-16 13:33:26.533298'::timestamp, 1);
INSERT INTO issues (id, student_id, room_id, technician_id, title, description, photo_filename, status, created_at, updated_at, closed_at, resolution_minutes) VALUES (2, 6, 2, 7, 'Masa lambası yanmıyor', 'Pencere yanındaki çalışma masasının lambası anahtara basıldığında yanmıyor.', NULL, 'assigned', '2026-12-16 15:54:06.949169'::timestamp, '2026-12-16 15:54:08.313269'::timestamp, NULL, NULL);
INSERT INTO issues (id, student_id, room_id, technician_id, title, description, photo_filename, status, created_at, updated_at, closed_at, resolution_minutes) VALUES (3, 9, 3, 7, 'ariza', 'oda arizali', NULL, 'closed', '2026-12-17 08:35:23.225909'::timestamp, '2026-12-17 08:38:06.298788'::timestamp, '2026-12-17 08:38:06.297728'::timestamp, 2);
ALTER SEQUENCE issues_id_seq RESTART WITH 4;

CREATE TABLE room_assignments (
	id SERIAL NOT NULL,
	student_id INTEGER NOT NULL,
	room_id INTEGER NOT NULL,
	start_date DATE NOT NULL,
	end_date DATE,
	assigned_by_id INTEGER,
	PRIMARY KEY (id),
	CONSTRAINT ck_assignment_dates CHECK (end_date IS NULL OR end_date >= start_date),
	FOREIGN KEY(student_id) REFERENCES users (id) ON DELETE RESTRICT,
	FOREIGN KEY(room_id) REFERENCES rooms (id) ON DELETE RESTRICT,
	FOREIGN KEY(assigned_by_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX ix_room_assignments_room_id ON room_assignments (room_id);
CREATE INDEX ix_room_assignments_student_id ON room_assignments (student_id);
CREATE UNIQUE INDEX uq_one_active_assignment_per_student ON room_assignments (student_id) WHERE end_date IS NULL;
INSERT INTO room_assignments (id, student_id, room_id, start_date, end_date, assigned_by_id) VALUES (1, 4, 1, '2026-12-16'::date, NULL, 1);
INSERT INTO room_assignments (id, student_id, room_id, start_date, end_date, assigned_by_id) VALUES (2, 6, 2, '2026-12-16'::date, NULL, 1);
INSERT INTO room_assignments (id, student_id, room_id, start_date, end_date, assigned_by_id) VALUES (3, 2, 2, '2026-12-17'::date, NULL, 1);
INSERT INTO room_assignments (id, student_id, room_id, start_date, end_date, assigned_by_id) VALUES (4, 9, 3, '2026-12-17'::date, NULL, 1);
ALTER SEQUENCE room_assignments_id_seq RESTART WITH 5;

CREATE TABLE technician_skills (
	technician_id INTEGER NOT NULL,
	skill_id INTEGER NOT NULL,
	PRIMARY KEY (technician_id, skill_id),
	FOREIGN KEY(technician_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(skill_id) REFERENCES maintenance_skills (id) ON DELETE CASCADE
);
INSERT INTO technician_skills (technician_id, skill_id) VALUES (3, 1);
INSERT INTO technician_skills (technician_id, skill_id) VALUES (7, 1);

CREATE TABLE issue_ratings (
	issue_id INTEGER NOT NULL,
	technician_id INTEGER NOT NULL,
	stars INTEGER NOT NULL,
	comment VARCHAR(1000),
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (issue_id),
	CONSTRAINT ck_issue_ratings_stars_range CHECK (stars >= 1 AND stars <= 5),
	CONSTRAINT ck_issue_ratings_comment_length CHECK (comment IS NULL OR length(comment) <= 1000),
	FOREIGN KEY(issue_id) REFERENCES issues (id) ON DELETE CASCADE,
	FOREIGN KEY(technician_id) REFERENCES users (id) ON DELETE RESTRICT
);
CREATE INDEX ix_issue_ratings_technician_id ON issue_ratings (technician_id);
INSERT INTO issue_ratings (issue_id, technician_id, stars, comment, created_at) VALUES (1, 3, 5, 'QA verified 010c7d5', '2026-12-16 13:33:30.101480'::timestamp);

CREATE TABLE issue_status_history (
	id SERIAL NOT NULL,
	issue_id INTEGER NOT NULL,
	changed_by_id INTEGER,
	from_status VARCHAR(20),
	to_status VARCHAR(20) NOT NULL,
	note VARCHAR(255),
	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(issue_id) REFERENCES issues (id) ON DELETE CASCADE,
	FOREIGN KEY(changed_by_id) REFERENCES users (id) ON DELETE SET NULL
);
CREATE INDEX ix_issue_status_history_issue_id ON issue_status_history (issue_id);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (1, 1, 4, NULL, 'open', 'Talep oluşturuldu', '2026-12-16 13:31:45.048357'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (2, 1, 1, 'open', 'assigned', 'Şu teknisyene atandı: QA Tech 010c7d5', '2026-12-16 13:32:02.816969'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (3, 1, 3, 'assigned', 'in_progress', 'QA started 010c7d5', '2026-12-16 13:33:21.644823'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (4, 1, 3, 'in_progress', 'closed', 'QA closed 010c7d5', '2026-12-16 13:33:26.557784'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (5, 2, 6, NULL, 'open', 'Talep oluşturuldu', '2026-12-16 15:54:06.977355'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (6, 2, 8, 'open', 'assigned', 'Şu teknisyene atandı: Ece Teknisyen', '2026-12-16 15:54:08.335903'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (7, 3, 9, NULL, 'open', 'Talep oluşturuldu', '2026-12-17 08:35:23.284696'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (8, 3, 1, 'open', 'assigned', 'Şu teknisyene atandı: Ece Teknisyen', '2026-12-17 08:36:03.105518'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (9, 3, 7, 'assigned', 'in_progress', NULL, '2026-12-17 08:37:47.693189'::timestamp);
INSERT INTO issue_status_history (id, issue_id, changed_by_id, from_status, to_status, note, created_at) VALUES (10, 3, 7, 'in_progress', 'closed', NULL, '2026-12-17 08:38:06.321877'::timestamp);
ALTER SEQUENCE issue_status_history_id_seq RESTART WITH 11;
COMMIT;
