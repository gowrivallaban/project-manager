import { Alert, Button, Space } from "antd";
import type { PendingAction } from "./useChatStream";

/** Human-in-the-loop confirmation for an AI-proposed write action. */
export default function PendingActionCard({
  action,
  disabled,
  onResolve,
}: {
  action: PendingAction;
  disabled?: boolean;
  onResolve: (approved: boolean) => void;
}) {
  return (
    <Alert
      type="warning"
      showIcon
      message="The assistant wants to make a change"
      description={
        <div>
          <div style={{ marginBottom: 8 }}>{action.description}</div>
          <Space>
            <Button
              type="primary"
              size="small"
              disabled={disabled}
              onClick={() => onResolve(true)}
            >
              Confirm
            </Button>
            <Button size="small" disabled={disabled} onClick={() => onResolve(false)}>
              Cancel
            </Button>
          </Space>
        </div>
      }
    />
  );
}
