DROP TABLE IF EXISTS collisions;

CREATE TABLE collisions (
    collision_index       text      PRIMARY KEY,
    date                  date      NOT NULL,
    time                  time      NOT NULL,
    day_of_week           smallint  NOT NULL,
    collision_severity    smallint  NOT NULL,
    road_type             smallint  NOT NULL,
    speed_limit           smallint,             -- NULL = không có dữ liệu (mã -1 trong CSV gốc)
    number_of_casualties  smallint  NOT NULL
);
