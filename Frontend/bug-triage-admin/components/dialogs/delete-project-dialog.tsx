"use client"

import { useState } from "react"
import { Button } from "@/components/ui/button"
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogFooter,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog"
import { projectService } from "@/lib/api/services/project.service"
import type { Project } from "@/lib/api/types"
import { AlertTriangle } from "lucide-react"

interface DeleteProjectDialogProps {
    project: Project | null
    open: boolean
    onOpenChange: (open: boolean) => void
    onSuccess: () => void
}

export function DeleteProjectDialog({ project, open, onOpenChange, onSuccess }: DeleteProjectDialogProps) {
    const [isLoading, setIsLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    const handleDelete = async () => {
        if (!project) return
        
        setError(null)
        setIsLoading(true)

        try {
            const response = await projectService.deleteProject(project.id)

            if (response.error) {
                setError(response.error.description)
            } else {
                onSuccess()
                onOpenChange(false)
            }
        } catch (err: any) {
            setError(err.message || "Failed to delete project")
        } finally {
            setIsLoading(false)
        }
    }

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent className="sm:max-w-[400px] bg-[#1e293b] border-[#334155] text-white">
                <DialogHeader>
                    <div className="flex items-center gap-3 text-red-500 mb-2">
                        <AlertTriangle size={24} />
                        <DialogTitle>Delete Project</DialogTitle>
                    </div>
                    <DialogDescription className="text-[#94a3b8]">
                        Are you sure you want to delete <strong>{project?.name}</strong>? This action cannot be undone and will remove all data associated with this project.
                    </DialogDescription>
                </DialogHeader>

                {error && (
                    <div className="bg-red-500/10 border border-red-500/50 rounded-lg p-3 text-red-500 text-sm">
                        {error}
                    </div>
                )}

                <DialogFooter className="gap-2 sm:gap-0 mt-4">
                    <Button
                        type="button"
                        variant="outline"
                        onClick={() => onOpenChange(false)}
                        className="border-[#334155] text-[#94a3b8] hover:bg-[#0f172a] bg-transparent"
                        disabled={isLoading}
                    >
                        Cancel
                    </Button>
                    <Button 
                        type="button" 
                        onClick={handleDelete}
                        className="bg-red-500 hover:bg-red-600 text-white" 
                        disabled={isLoading}
                    >
                        {isLoading ? "Deleting..." : "Delete Project"}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}
