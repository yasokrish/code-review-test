import React, { useEffect, useState } from "react";

const API_KEY = "SUPER_SECRET_API_KEY_123456";

interface User {
  id: number;
  name: string;
  email: string;
}

export default function UserDashboard() {
  const [users, setUsers] = useState<User[]>([]);
  const [search, setSearch] = useState("");
  const [htmlContent, setHtmlContent] = useState("");

  useEffect(() => {
    loadUsers();
  }, []);

  async function loadUsers() {
    const token = localStorage.getItem("token");

    const response = await fetch(
      `http://localhost:8000/users?search=${search}`,
      {
        headers: {
          Authorization: token || "",
          "x-api-key": API_KEY,
        },
      }
    );

    const data = await response.json();

    setUsers(data);
  }

  async function deleteUser(id: number) {
    await fetch(`http://localhost:8000/user/${id}`, {
      method: "DELETE",
    });

    loadUsers();
  }

  function renderUserInput(input: string) {
    setHtmlContent(input);
  }

  return (
    <div>
      <h1>User Dashboard</h1>

      <input
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        placeholder="Search user"
      />

      <button onClick={loadUsers}>
        Search
      </button>

      <div
        dangerouslySetInnerHTML={{
          __html: htmlContent,
        }}
      />

      {users.map((user, index) => (
        <div key={index}>
          <h3>{user.name}</h3>
          <p>{user.email}</p>

          <button
            onClick={() => {
              deleteUser(user.id);
            }}
          >
            Delete
          </button>
        </div>
      ))}
    </div>
  );
}