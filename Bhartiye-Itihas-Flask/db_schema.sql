CREATE TABLE IF NOT EXISTS users(
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(150) NOT NULL UNIQUE,
  password VARCHAR(255) NOT NULL,
  role ENUM('user','admin') NOT NULL DEFAULT 'user',
  blocked TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS categories(
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  slug VARCHAR(80) NOT NULL UNIQUE,
  description TEXT,
  heading VARCHAR(180) DEFAULT NULL,
  name_hi VARCHAR(160) DEFAULT NULL,
  description_en TEXT,
  description_hi TEXT,
  image VARCHAR(255) DEFAULT NULL,
  icon VARCHAR(60) DEFAULT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  is_published TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS periods(
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  sort_order INT NOT NULL DEFAULT 0,
  slug VARCHAR(100) DEFAULT NULL,
  name_hi VARCHAR(160) DEFAULT NULL,
  time_range VARCHAR(120) DEFAULT NULL,
  description_en TEXT,
  description_hi TEXT,
  theme_color VARCHAR(32) DEFAULT NULL,
  is_published TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS place_types(
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL UNIQUE,
  slug VARCHAR(80) DEFAULT NULL,
  name_hi VARCHAR(120) DEFAULT NULL,
  icon VARCHAR(40) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS stories(
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  title VARCHAR(200) NOT NULL,
  summary TEXT,
  content MEDIUMTEXT,
  image VARCHAR(255) DEFAULT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  heading VARCHAR(220) DEFAULT NULL,
  title_hi VARCHAR(220) DEFAULT NULL,
  summary_en TEXT,
  summary_hi TEXT,
  content_hi MEDIUMTEXT,
  period_id INT DEFAULT NULL,
  timeline_order INT NOT NULL DEFAULT 0,
  year_label VARCHAR(120) DEFAULT NULL,
  audio_url_en VARCHAR(255) DEFAULT NULL,
  audio_url_hi VARCHAR(255) DEFAULT NULL,
  audio_settings_json TEXT,
  sources_json MEDIUMTEXT,
  uncertainty_note TEXT,
  is_featured TINYINT(1) NOT NULL DEFAULT 0,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  INDEX(category_id),
  FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS story_chapters(
  id INT AUTO_INCREMENT PRIMARY KEY,
  story_id INT NOT NULL,
  chapter_order INT NOT NULL DEFAULT 1,
  title_en VARCHAR(220) NOT NULL,
  title_hi VARCHAR(220) DEFAULT NULL,
  content_en MEDIUMTEXT,
  content_hi MEDIUMTEXT,
  event_date_label VARCHAR(120) DEFAULT NULL,
  place_id INT DEFAULT NULL,
  image VARCHAR(255) DEFAULT NULL,
  audio_url_en VARCHAR(255) DEFAULT NULL,
  audio_url_hi VARCHAR(255) DEFAULT NULL,
  duration_sec INT NOT NULL DEFAULT 0,
  cues_json MEDIUMTEXT,
  sources_json TEXT,
  uncertainty_note TEXT,
  INDEX(story_id),
  FOREIGN KEY(story_id) REFERENCES stories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS characters(
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  title VARCHAR(200),
  intro TEXT,
  background MEDIUMTEXT,
  personality TEXT,
  image VARCHAR(255) DEFAULT NULL,
  persona_prompt TEXT,
  voice_pitch DECIMAL(3,2) NOT NULL DEFAULT 1.00,
  voice_rate DECIMAL(3,2) NOT NULL DEFAULT 1.00,
  heading VARCHAR(200) DEFAULT NULL,
  name_hi VARCHAR(180) DEFAULT NULL,
  title_hi VARCHAR(220) DEFAULT NULL,
  intro_en TEXT,
  intro_hi TEXT,
  background_en MEDIUMTEXT,
  background_hi MEDIUMTEXT,
  personality_en TEXT,
  personality_hi TEXT,
  period_id INT DEFAULT NULL,
  era_label VARCHAR(120) DEFAULT NULL,
  birth_year VARCHAR(80) DEFAULT NULL,
  death_year VARCHAR(80) DEFAULT NULL,
  silhouette_hint VARCHAR(200) DEFAULT NULL,
  sources_json MEDIUMTEXT,
  uncertainty_note TEXT,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0,
  INDEX(category_id),
  FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS places(
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  name VARCHAR(150) NOT NULL,
  location VARCHAR(200),
  description MEDIUMTEXT,
  image VARCHAR(255) DEFAULT NULL,
  period_id INT DEFAULT NULL,
  type_id INT DEFAULT NULL,
  heading VARCHAR(200) DEFAULT NULL,
  name_hi VARCHAR(180) DEFAULT NULL,
  location_hi VARCHAR(200) DEFAULT NULL,
  description_en MEDIUMTEXT,
  description_hi MEDIUMTEXT,
  lat DOUBLE DEFAULT NULL,
  lng DOUBLE DEFAULT NULL,
  coord_precision VARCHAR(40) NOT NULL DEFAULT 'exact',
  sources_json MEDIUMTEXT,
  uncertainty_note TEXT,
  related_character_ids VARCHAR(255) DEFAULT NULL,
  related_story_ids VARCHAR(255) DEFAULT NULL,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0,
  INDEX(category_id),
  FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS media_assets(
  id INT AUTO_INCREMENT PRIMARY KEY,
  entity_type VARCHAR(40) NOT NULL DEFAULT 'general',
  entity_id INT DEFAULT 0,
  file_path VARCHAR(255) DEFAULT NULL,
  external_url VARCHAR(500) DEFAULT NULL,
  title VARCHAR(200) DEFAULT NULL,
  alt_text VARCHAR(255) DEFAULT NULL,
  caption_en TEXT,
  caption_hi TEXT,
  attribution VARCHAR(255) DEFAULT NULL,
  source_name VARCHAR(200) DEFAULT NULL,
  source_url VARCHAR(500) DEFAULT NULL,
  license_name VARCHAR(160) DEFAULT NULL,
  license_url VARCHAR(500) DEFAULT NULL,
  usage_notes TEXT,
  sort_order INT NOT NULL DEFAULT 0,
  is_primary TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS journeys(
  id INT AUTO_INCREMENT PRIMARY KEY,
  title_en VARCHAR(200) NOT NULL,
  title_hi VARCHAR(200) DEFAULT NULL,
  slug VARCHAR(120) DEFAULT NULL,
  category_id INT DEFAULT NULL,
  period_id INT DEFAULT NULL,
  story_id INT DEFAULT NULL,
  description_en TEXT,
  description_hi TEXT,
  uncertainty_note TEXT,
  sources_json TEXT,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS journey_stops(
  id INT AUTO_INCREMENT PRIMARY KEY,
  journey_id INT NOT NULL,
  stop_order INT NOT NULL DEFAULT 1,
  place_id INT NOT NULL,
  title_en VARCHAR(200) DEFAULT NULL,
  title_hi VARCHAR(200) DEFAULT NULL,
  notes_en TEXT,
  notes_hi TEXT,
  character_ids VARCHAR(255) DEFAULT NULL,
  is_uncertain TINYINT(1) NOT NULL DEFAULT 0,
  INDEX(journey_id),
  FOREIGN KEY(journey_id) REFERENCES journeys(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS timeline_events(
  id INT AUTO_INCREMENT PRIMARY KEY,
  period_id INT DEFAULT NULL,
  category_id INT DEFAULT NULL,
  event_order INT NOT NULL DEFAULT 1,
  year_label VARCHAR(120) DEFAULT NULL,
  title_en VARCHAR(220) NOT NULL,
  title_hi VARCHAR(220) DEFAULT NULL,
  event_type VARCHAR(40) NOT NULL DEFAULT 'event',
  summary_en TEXT,
  summary_hi TEXT,
  story_id INT DEFAULT NULL,
  character_id INT DEFAULT NULL,
  place_id INT DEFAULT NULL,
  is_uncertain TINYINT(1) NOT NULL DEFAULT 0,
  uncertainty_note TEXT,
  sources_json TEXT,
  is_published TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS monument_parts(
  id INT AUTO_INCREMENT PRIMARY KEY,
  place_id INT NOT NULL,
  media_id INT DEFAULT NULL,
  part_name_en VARCHAR(180) NOT NULL,
  part_name_hi VARCHAR(180) DEFAULT NULL,
  x_pct DOUBLE NOT NULL DEFAULT 50,
  y_pct DOUBLE NOT NULL DEFAULT 50,
  description_en TEXT,
  description_hi TEXT,
  period_note VARCHAR(200) DEFAULT NULL,
  source_url VARCHAR(500) DEFAULT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  INDEX(place_id),
  FOREIGN KEY(place_id) REFERENCES places(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS artifacts(
  id INT AUTO_INCREMENT PRIMARY KEY,
  title_en VARCHAR(200) NOT NULL,
  title_hi VARCHAR(200) DEFAULT NULL,
  artifact_type VARCHAR(40) NOT NULL DEFAULT 'coin',
  period_id INT DEFAULT NULL,
  category_id INT DEFAULT NULL,
  place_id INT DEFAULT NULL,
  character_id INT DEFAULT NULL,
  material VARCHAR(120) DEFAULT NULL,
  dating_label VARCHAR(120) DEFAULT NULL,
  description_en TEXT,
  description_hi TEXT,
  image VARCHAR(255) DEFAULT NULL,
  model_style VARCHAR(40) DEFAULT 'coin',
  museum_or_archive VARCHAR(220) DEFAULT NULL,
  source_url VARCHAR(500) DEFAULT NULL,
  license_note VARCHAR(255) DEFAULT NULL,
  is_uncertain TINYINT(1) NOT NULL DEFAULT 0,
  uncertainty_note TEXT,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  sort_order INT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS dynasty_nodes(
  id INT AUTO_INCREMENT PRIMARY KEY,
  tree_group VARCHAR(120) NOT NULL DEFAULT 'Swarajya (Bhosale)',
  name_en VARCHAR(180) NOT NULL,
  name_hi VARCHAR(180) DEFAULT NULL,
  title_en VARCHAR(200) DEFAULT NULL,
  title_hi VARCHAR(200) DEFAULT NULL,
  reign_label VARCHAR(120) DEFAULT NULL,
  parent_id INT DEFAULT NULL,
  character_id INT DEFAULT NULL,
  category_id INT DEFAULT NULL,
  period_id INT DEFAULT NULL,
  bio_en TEXT,
  bio_hi TEXT,
  sort_order INT NOT NULL DEFAULT 0,
  is_uncertain TINYINT(1) NOT NULL DEFAULT 0,
  is_published TINYINT(1) NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS quiz(
  id INT AUTO_INCREMENT PRIMARY KEY,
  category_id INT NOT NULL,
  question TEXT NOT NULL,
  a VARCHAR(255) NOT NULL,
  b VARCHAR(255) NOT NULL,
  c VARCHAR(255) NOT NULL,
  d VARCHAR(255) NOT NULL,
  answer CHAR(1) NOT NULL,
  question_hi TEXT,
  explanation_en TEXT,
  explanation_hi TEXT,
  is_published TINYINT(1) NOT NULL DEFAULT 1,
  INDEX(category_id),
  FOREIGN KEY(category_id) REFERENCES categories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS progress(
  user_id INT NOT NULL,
  story_id INT NOT NULL,
  scene_index INT NOT NULL DEFAULT 0,
  completed TINYINT(1) NOT NULL DEFAULT 0,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY(user_id,story_id),
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY(story_id) REFERENCES stories(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS quiz_completions(
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT DEFAULT NULL,
  guest_token VARCHAR(64) DEFAULT NULL,
  category_id INT NOT NULL,
  score INT NOT NULL DEFAULT 0,
  total INT NOT NULL DEFAULT 0,
  completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS saved_collections(
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT DEFAULT NULL,
  guest_token VARCHAR(64) DEFAULT NULL,
  collection_type VARCHAR(30) NOT NULL DEFAULT 'read_later',
  entity_type VARCHAR(30) NOT NULL,
  entity_id INT NOT NULL,
  note TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS feedback_reports(
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT DEFAULT NULL,
  page_url VARCHAR(300) DEFAULT NULL,
  entity_type VARCHAR(40) DEFAULT NULL,
  entity_id INT DEFAULT NULL,
  issue_type VARCHAR(40) NOT NULL DEFAULT 'wrong_detail',
  message TEXT NOT NULL,
  reporter_name VARCHAR(120) DEFAULT NULL,
  reporter_email VARCHAR(160) DEFAULT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'open',
  admin_notes TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS settings(
  k VARCHAR(60) PRIMARY KEY,
  v TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
