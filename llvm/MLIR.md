# MLIR
* [](https://www.youtube.com/redirect?event=video_description&redir_token=QUM4Zm9rUUNrRUU2Ulc3Y3ZaMmItbjl0dkNmcXxBTl9pYzRkMngwYTBROThvYW4xNkhDLU9CVEI0cFRVQWcxM1AyX0VoYkxuTi05anhRUm1UUWNzMFlLTXE1RlBaamM0d0xpalc2NHc0WTZqZjVKRWpDMDR2SW1rX1VMU0piZVZw&q=https%3A%2F%2Fllvm.org%2Fdevmtg%2F2020-09%2Fslides%2FMLIR_Tutorial.pdf&v=Y4SvqTtOIDk)

## [MLIR Tutorial](https://www.youtube.com/watch?v=Y4SvqTtOIDk)

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/02dbf0cc-c10f-491a-9449-2433df320f19" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/0f01d226-e7d2-4cdf-a8b0-f17ef6370bc9" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/6625d3d5-bbe1-4bcf-b011-1ec7915661f9" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/bb3f9453-ab33-49b0-8681-e0773cae744a" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/21e69cf4-a3dd-4c49-a9e3-711e706523e1" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/151fd80a-00d0-4642-873a-d52a86a0a114" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/79d55bb3-323b-4ce8-bd33-f4893b94ad71" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/2b779eee-56d8-4a98-b464-964633f041ad" />

<img width="1153" height="641" alt="image" src="https://github.com/user-attachments/assets/a59a87a4-8da7-4803-a60e-5420470f7c1c" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/51cc317e-3b9a-4ce0-a61e-2a575af5243b" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/a2feac41-9d10-462e-bb27-ea3e0279e2ab" />

operation -> region -> blocks

https://chatgpt.com/g/g-p-6978a1e65c808191bf079ef8413db003-llvm/c/6aa12232-4188-83e8-8ace-abef3f75a815

```mlir
Region
 ├── ^entry
 │    └── operations
 │
 ├── ^then
 │    └── operations
 │
 └── ^else
      └── operations
```

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/26661ac3-d296-4e53-8c65-52988a031ea9" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/a978f2a7-88ff-460b-85b7-87486ff049cb" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/e2923293-a67e-49e0-a351-87817da83149" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/1e9d9195-393e-4beb-8c57-8b7ff1b34e02" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/44f493ee-447d-424e-89af-ba27139e07fa" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/84ad4baf-85d9-4a2f-a307-2fb66d4f1078" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/aafcf811-e361-48de-8bfb-1fd56aa17c7c" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/08499eb3-914e-42eb-bd17-c7c638b23a93" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/d62e5ae6-6a9d-4e9e-ae48-82d029a004e9" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/79157e7d-cae4-4a95-8e04-853faa7ba6c6" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/d5a017fd-712a-408f-98ec-d26131b3fd51" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/557dfb54-42b8-4a77-aea3-fc645b6514c0" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/d9e6d397-10ed-41ce-bd8d-e7199925a887" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/594fe64c-4f83-482c-836a-edda32aa923a" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/0591c7b0-ca93-4108-a32c-b2788926e20d" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/4181e7fb-ba5b-429a-84d5-ba0f60b1a2a8" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/b78ed3f8-0bfd-450e-9e83-da5ac90a60f7" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/fabcd7e9-ce11-4991-a145-2b2c9b8ca2a6" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/599c1322-84b4-4b82-83b5-6791b52166c5" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/3a3ebffa-0afc-4abd-8719-d953ed468d4e" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/8e1fd02f-9909-425f-b6ee-a011930fca27" />

<img width="1305" height="729" alt="image" src="https://github.com/user-attachments/assets/bf84f509-1008-4a6d-8650-1f4828e1157a" />
