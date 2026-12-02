import { apiClient } from '../client'
import { ENDPOINTS } from '../config'
import type { Project, CreateProjectRequest, ApiResponse } from '../types'

class ProjectService {
    async getProjects(): Promise<ApiResponse<Project[]>> {
        return apiClient.get<Project[]>(ENDPOINTS.PROJECTS)
    }

    async createProject(data: CreateProjectRequest): Promise<ApiResponse<{ id: number; name: string }>> {
        return apiClient.post(ENDPOINTS.PROJECTS, data)
    }

    async deleteProject(id: number): Promise<ApiResponse<void>> {
        return apiClient.delete(ENDPOINTS.PROJECT_BY_ID(id))
    }
}

export const projectService = new ProjectService()
