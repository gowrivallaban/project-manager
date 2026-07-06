import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  App as AntApp,
  Button,
  Card,
  Col,
  Empty,
  Input,
  Row,
  Segmented,
  Select,
  Space,
  Spin,
  Typography,
} from "antd";
import { PlusOutlined, SortAscendingOutlined, SortDescendingOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createProject, listProjects } from "../api/endpoints/projects";
import { useConfig } from "../config/ConfigContext";
import { useIsAdmin } from "../auth/AuthContext";
import RagBadge from "../components/RagBadge";
import ProjectForm from "../components/ProjectForm";
import ProjectProgress from "../components/ProjectProgress";
import ChatPanel from "../ai/ChatPanel";
import type { ProjectInput, SortField, SortOrder } from "../types/project";

export default function LandingPage() {
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();

  const [search, setSearch] = useState("");
  const [ragFilter, setRagFilter] = useState<string | undefined>();
  const [sort, setSort] = useState<SortField>(
    config.landing.default_sort.value as SortField,
  );
  const [order, setOrder] = useState<SortOrder>(config.landing.default_sort.order);
  const [formOpen, setFormOpen] = useState(false);

  const { data: projects, isLoading } = useQuery({
    queryKey: ["projects", { search, ragFilter, sort, order }],
    queryFn: () =>
      listProjects({ search: search || undefined, rag_status: ragFilter, sort, order }),
  });

  const createMut = useMutation({
    mutationFn: (input: ProjectInput) => createProject(input),
    onSuccess: () => {
      message.success("Project created");
      setFormOpen(false);
      qc.invalidateQueries({ queryKey: ["projects"] });
    },
    onError: () => message.error("Could not create project"),
  });

  const sortOptions = useMemo(
    () => config.landing.sort_options.map((o) => ({ value: o.value, label: o.label })),
    [config.landing.sort_options],
  );

  return (
    <div>
      <Row justify="space-between" align="middle" style={{ marginBottom: 16 }}>
        <Typography.Title level={3} style={{ margin: 0 }}>
          {config.app.company_name} — Projects
        </Typography.Title>
        {isAdmin && (
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setFormOpen(true)}>
            New project
          </Button>
        )}
      </Row>

      <Space wrap style={{ marginBottom: 16 }}>
        <Input.Search
          placeholder="Search by name"
          allowClear
          style={{ width: 240 }}
          onSearch={setSearch}
          onChange={(e) => !e.target.value && setSearch("")}
        />
        <Select
          allowClear
          placeholder="RAG status"
          style={{ width: 180 }}
          value={ragFilter}
          onChange={setRagFilter}
          options={config.rag_statuses.map((r) => ({ value: r.value, label: r.label }))}
        />
        <Select
          style={{ width: 180 }}
          value={sort}
          onChange={(v) => setSort(v as SortField)}
          options={sortOptions}
        />
        <Segmented
          value={order}
          onChange={(v) => setOrder(v as SortOrder)}
          options={[
            { value: "asc", icon: <SortAscendingOutlined />, label: "Asc" },
            { value: "desc", icon: <SortDescendingOutlined />, label: "Desc" },
          ]}
        />
      </Space>

      {isLoading ? (
        <div style={{ textAlign: "center", padding: 48 }}>
          <Spin size="large" />
        </div>
      ) : !projects?.length ? (
        <Empty description="No projects yet" />
      ) : (
        <Row gutter={[16, 16]}>
          {projects.map((p) => (
            <Col xs={24} sm={12} lg={8} key={p.id}>
              <Link to={`/projects/${p.id}`}>
                <Card hoverable title={p.name} extra={<RagBadge value={p.rag_status} />}>
                  <Space direction="vertical" style={{ width: "100%" }} size={8}>
                    <Typography.Text type="secondary">
                      Go-live: {p.go_live_date || "—"}
                    </Typography.Text>
                    <ProjectProgress projectId={p.id} />
                  </Space>
                </Card>
              </Link>
            </Col>
          ))}
        </Row>
      )}

      <ProjectForm
        open={formOpen}
        submitting={createMut.isPending}
        onCancel={() => setFormOpen(false)}
        onSubmit={(v) => createMut.mutate(v)}
      />

      <ChatPanel />
    </div>
  );
}
