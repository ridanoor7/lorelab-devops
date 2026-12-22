-- LoreLab schema (runs once, on the first start with an empty data volume)
CREATE TABLE IF NOT EXISTS world (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    genre       VARCHAR(60)  NOT NULL DEFAULT 'High Fantasy',
    description TEXT         NOT NULL,
    created_at  TIMESTAMP    DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS character (
    id          SERIAL PRIMARY KEY,
    world_id    INTEGER NOT NULL REFERENCES world(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    role        VARCHAR(80)  NOT NULL,
    faction     VARCHAR(80)  NOT NULL DEFAULT 'Unaffiliated',
    ability     VARCHAR(120) NOT NULL,
    description TEXT         NOT NULL
);
CREATE TABLE IF NOT EXISTS location (
    id          SERIAL PRIMARY KEY,
    world_id    INTEGER NOT NULL REFERENCES world(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    kind        VARCHAR(80)  NOT NULL,
    description TEXT         NOT NULL
);
CREATE TABLE IF NOT EXISTS artifact (
    id          SERIAL PRIMARY KEY,
    world_id    INTEGER NOT NULL REFERENCES world(id) ON DELETE CASCADE,
    name        VARCHAR(100) NOT NULL,
    power       VARCHAR(120) NOT NULL,
    description TEXT         NOT NULL
);

-- one example world so the app is not empty on the first visit
INSERT INTO world (name, genre, description)
VALUES ('The Kingdom of Elarion', 'High Fantasy', 'A moonlit kingdom where ancient stars whisper to forgotten kings.');
INSERT INTO character (world_id, name, role, faction, ability, description)
VALUES (1, 'Lyra Moonfall', 'Star Guardian', 'The Silver Order', 'Moonfire', 'Keeper of the last star-gate of Elarion.');
