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
import { employeeService } from "@/lib/api/services/employee.service"
import type { Employee } from "@/lib/api/types"
import { AlertTriangle } from "lucide-react"

interface DeleteEmployeeDialogProps {
    employee: Employee | null
    open: boolean
    onOpenChange: (open: boolean) => void
    onSuccess: () => void
}

export function DeleteEmployeeDialog({ employee, open, onOpenChange, onSuccess }: DeleteEmployeeDialogProps) {
    const [isLoading, setIsLoading] = useState(false)
    const [error, setError] = useState<string | null>(null)

    const handleDelete = async () => {
        if (!employee) return
        
        setError(null)
        setIsLoading(true)

        try {
            const response = await employeeService.deleteEmployee(employee.id)

            if (response.error) {
                setError(response.error.description)
            } else {
                onSuccess()
                onOpenChange(false)
            }
        } catch (err: any) {
            setError(err.message || "Failed to delete employee")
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
                        <DialogTitle>Delete Employee</DialogTitle>
                    </div>
                    <DialogDescription className="text-[#94a3b8]">
                        Are you sure you want to delete <strong>{employee?.name}</strong>? This action cannot be undone and will also remove their associated user account.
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
                        {isLoading ? "Deleting..." : "Delete Employee"}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    )
}
