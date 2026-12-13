erDiagram
DEPARTMENT ||--o{ STUDENT : has
DEPARTMENT ||--o{ INSTRUCTOR : has
DEPARTMENT ||--o{ COURSE : offers
STUDENT ||--o{ ENROLLMENT : registers
COURSE ||--o{ ENROLLMENT : contains
ENROLLMENT ||--|| GRADE : receives