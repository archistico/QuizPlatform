ALTER TABLE question_revision ADD COLUMN prompt_markup TEXT NULL;
ALTER TABLE question_revision ADD COLUMN explanation_markup TEXT NULL;
ALTER TABLE answer_option ADD COLUMN label_markup TEXT NULL;
