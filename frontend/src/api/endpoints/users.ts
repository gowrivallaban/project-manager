import { api } from "../client";
import type { Role, User } from "../../types";

export async function listUsers(): Promise<User[]> {
  const { data } = await api.get<User[]>("/users");
  return data;
}

export interface CreateUserInput {
  username: string;
  email: string;
  password: string;
  full_name?: string;
  employee_id?: string;
  role: Role;
}

export async function createUser(input: CreateUserInput): Promise<User> {
  const { data } = await api.post<User>("/users", input);
  return data;
}

export interface UpdateUserInput {
  email?: string;
  full_name?: string;
  employee_id?: string;
  role?: Role;
  is_active?: boolean;
}

export async function updateUser(id: number, input: UpdateUserInput): Promise<User> {
  const { data } = await api.patch<User>(`/users/${id}`, input);
  return data;
}

export async function resetPassword(id: number): Promise<{ temp_password: string }> {
  const { data } = await api.post<{ temp_password: string }>(`/users/${id}/reset-password`);
  return data;
}
