import { useEffect, useMemo } from "react";
import {
  Navigate,
  Outlet,
  useLocation,
  useNavigate,
  useParams,
} from "react-router-dom";
import { Breadcrumb, Layout, Menu, Spin } from "antd";
import { useQuery } from "@tanstack/react-query";
import { getProject } from "../api/endpoints/projects";
import { useConfig } from "../config/ConfigContext";

const { Sider, Content } = Layout;

// Section key (YAML) → route slug.
const KEY_TO_SLUG: Record<string, string> = {
  overview: "overview",
  impacted_applications: "impacted-applications",
  meetings: "meetings",
  solution_intents: "solution-intents",
  risks: "risks",
  milestones: "milestones",
  status_log: "status-log",
  executive: "executive",
  audit: "audit",
};

export default function ProjectLayout() {
  const config = useConfig();
  const { projectId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();

  const pid = Number(projectId);
  const { data: project, isLoading, isError } = useQuery({
    queryKey: ["project", pid],
    queryFn: () => getProject(pid),
    enabled: Number.isFinite(pid),
  });

  const sections = useMemo(
    () => [...config.sections].sort((a, b) => a.order - b.order),
    [config.sections],
  );

  const currentSlug = location.pathname.split("/")[3] || "overview";

  // Redirect the bare /projects/:id to the first enabled section.
  useEffect(() => {
    if (location.pathname === `/projects/${projectId}` && sections.length) {
      navigate(`/projects/${projectId}/${KEY_TO_SLUG[sections[0].key]}`, { replace: true });
    }
  }, [location.pathname, projectId, sections, navigate]);

  if (!Number.isFinite(pid)) return <Navigate to="/" replace />;
  if (isLoading) {
    return (
      <div style={{ textAlign: "center", padding: 48 }}>
        <Spin size="large" />
      </div>
    );
  }
  if (isError || !project) return <Navigate to="/" replace />;

  return (
    <Layout style={{ background: "#fff" }}>
      <Sider width={220} style={{ background: "#fafafa" }} breakpoint="lg" collapsedWidth={0}>
        <Menu
          mode="inline"
          style={{ height: "100%", background: "#fafafa", borderRight: 0 }}
          selectedKeys={[currentSlug]}
          items={sections.map((s) => ({ key: KEY_TO_SLUG[s.key], label: s.label }))}
          onClick={({ key }) => navigate(`/projects/${projectId}/${key}`)}
        />
      </Sider>
      <Content style={{ paddingInline: 24, minHeight: "70vh" }}>
        <Breadcrumb
          style={{ margin: "8px 0 16px" }}
          items={[
            { title: <a onClick={() => navigate("/")}>Projects</a> },
            { title: project.name },
          ]}
        />
        <Outlet context={{ project }} />
      </Content>
    </Layout>
  );
}
